"""漏斗流程引擎：5 阶段编排，回调驱动供双 UI（CLI / Streamlit）共享。

核心设计：
- 引擎本身零 UI 依赖，通过回调将进度和结果传给上层
- CLI 和 Streamlit 各自实现回调处理器（callbacks）
- 支持早期退出（红灯淘汰）和 human_input 暂停
"""

from __future__ import annotations

import json
import traceback
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional, Protocol

from crewai import Crew, Process

from zongheti_ai.config import settings
from zongheti_ai.models.debate import ConflictItem, DebateMemo
from zongheti_ai.models.decision import DecisionVerdict, FinalDecision
from zongheti_ai.models.deep_dive import (
    DeepDiveBundle,
    DesignPlan,
    EconModel,
    InvestmentMetrics,
    LeasingProjection,
    LegalReview,
    RevitalizationPlan,
    TaxFinancePlan,
)
from zongheti_ai.models.dossier import HistoricalData, ProjectDossier
from zongheti_ai.models.screening import ScreeningDecision, SingleScreeningResult
from zongheti_ai.yaml_loader.loader import (
    build_crew,
    create_agents,
    create_tasks,
    load_redlines,
)
from zongheti_ai.flow.redline_router import apply_redlines, parse_screening_result
from zongheti_ai.tools.conflict_checker import cross_check_all


# ═══════════════════════════════════════════════════════════
# 回调协议
# ═══════════════════════════════════════════════════════════

class FlowCallbacks(Protocol):
    """流程回调协议。CLI 和 Streamlit UI 各自实现此接口。"""

    def on_phase_start(self, phase_name: str, description: str) -> None:
        """阶段开始通知。"""
        ...

    def on_phase_end(self, phase_name: str, result: object | None) -> None:
        """阶段结束 + 结构化结果。"""
        ...

    def on_progress(self, agent_name: str, message: str) -> None:
        """Agent 内部进度通知。"""
        ...

    def on_human_input_required(self, prompt: str, context: dict) -> str:
        """请求人工拍板，返回决策字符串 (approve/reject/conditional)。"""
        ...


# 默认回调（静默模式，供测试使用）
class _SilentCallbacks:
    def on_phase_start(self, phase_name: str, description: str) -> None:
        pass

    def on_phase_end(self, phase_name: str, result: object | None) -> None:
        pass

    def on_progress(self, agent_name: str, message: str) -> None:
        pass

    def on_human_input_required(self, prompt: str, context: dict) -> str:
        return "conditional"


# ═══════════════════════════════════════════════════════════
# 结果解析辅助
# ═══════════════════════════════════════════════════════════

def _safe_parse_json(raw: str) -> dict:
    """安全地将字符串解析为 JSON dict。"""
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"raw": raw[:500]}


def _get_crew_output(crew: Crew, task_name: str) -> str:
    """从 Crew 执行结果中提取指定 task 的原始输出字符串。"""
    try:
        raw = crew.crew_output
        if raw and hasattr(raw, "raw"):
            return str(raw.raw)
        if raw and hasattr(raw, "tasks_output"):
            for to in raw.tasks_output:
                if hasattr(to, "raw"):
                    return str(to.raw)
        return str(raw) if raw else "{}"
    except Exception:
        return "{}"


# ═══════════════════════════════════════════════════════════
# 引擎主类
# ═══════════════════════════════════════════════════════════

class FlowEngine:
    """资产盘活投资决策漏斗流程引擎。

    用法:
        engine = FlowEngine()
        decision = engine.run("XX市体育中心，3万㎡，闲置中")
    """

    def __init__(self, callbacks: FlowCallbacks | None = None) -> None:
        self.callbacks = callbacks or _SilentCallbacks()
        self.industry: str = self._detect_industry()
        self.agents: list = []
        self.task_map: dict = {}
        self.redlines: dict = {}

        # 产出路径
        self.output_dir = settings.project_root / settings.OUTPUT_DIR
        self._init_outputs()

    def _detect_industry(self) -> str:
        """从 business_line.yaml 读取产业方向。"""
        import yaml

        path = settings.project_root / "config" / "business_line.yaml"
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f)["industry"]

    def _init_outputs(self) -> None:
        """确保产出目录存在。"""
        for sub in ("dossiers", "screening", "deep_dive", "debates", "decisions"):
            (self.output_dir / sub).mkdir(parents=True, exist_ok=True)

    def _save_json(self, subdir: str, filename: str, data: object) -> Path:
        """将 Pydantic 模型或 dict 保存为 JSON 文件。"""
        path = self.output_dir / subdir / filename
        if hasattr(data, "model_dump_json"):
            content = data.model_dump_json(indent=2, ensure_ascii=False)
        else:
            content = json.dumps(data, indent=2, ensure_ascii=False, default=str)
        path.write_text(content, encoding="utf-8")
        return path

    # ── 主流程 ────────────────────────────────────────────

    def run(self, project_input: str) -> FinalDecision:
        """执行完整的 5 阶段漏斗流程。

        参数:
            project_input: 用户输入的项目描述文本

        返回:
            FinalDecision（含所有阶段结果路径）
        """
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

        # ── 初始化：加载所有 Agent / Task / 阈值 ──
        self.agents = create_agents(self.industry)
        self.task_map = create_tasks(self.agents, self.industry)
        self.redlines = load_redlines(self.industry)

        self.callbacks.on_progress("系统", f"已加载 {len(self.agents)} 个 Agent，产业方向: {self.industry}")

        # ═══════════════════════════════════════════════════
        # 阶段 1: 前期拓展
        # ═══════════════════════════════════════════════════
        self.callbacks.on_phase_start("前期拓展", "收集项目资料，输出结构化档案…")

        sourcing_crew = build_crew(
            agent_names=["前期拓展经理"],
            task_names=["sourcing"],
            agents=self.agents,
            task_map=self.task_map,
            process=Process.sequential,
        )
        sourcing_result = sourcing_crew.kickoff(inputs={"project_input": project_input})
        raw_dossier = _get_crew_output(sourcing_crew, "sourcing")
        dossier_data = _safe_parse_json(raw_dossier)

        try:
            dossier = ProjectDossier(
                project_name=dossier_data.get("project_name", "未命名项目"),
                address=dossier_data.get("address", ""),
                land_area_sqm=dossier_data.get("land_area_sqm"),
                building_area_sqm=dossier_data.get("building_area_sqm"),
                land_use_type=dossier_data.get("land_use_type"),
                current_status=dossier_data.get("current_status"),
                ownership=dossier_data.get("ownership"),
                planning_conditions=dossier_data.get("planning_conditions"),
                nearby_facilities=dossier_data.get("nearby_facilities", []),
                policy_window=dossier_data.get("policy_window"),
                social_impact=dossier_data.get("social_impact"),
                attachments=dossier_data.get("attachments", []),
            )
        except Exception:
            dossier = ProjectDossier(project_name=project_input[:50], address="")
            self.callbacks.on_progress("系统", f"⚠️ Dossier 解析降级: {traceback.format_exc()[:200]}")

        dossier_path = self._save_json("dossiers", f"dossier_{ts}.json", dossier)
        self.callbacks.on_phase_end("前期拓展", dossier)

        # ═══════════════════════════════════════════════════
        # 阶段 2: 初筛 — 三线并行
        # ═══════════════════════════════════════════════════
        self.callbacks.on_phase_start("初筛", "三线并行：权属尽调 | 政策规划 | 市场风险…")

        screening_tasks = [
            ("权属尽调员", "screening_due_diligence"),
            ("政策规划筛查员", "screening_policy"),
            ("市场风险分析师", "screening_market"),
        ]

        screening_results: list[SingleScreeningResult] = []

        def _run_single_screening(agent_role: str, task_name: str) -> SingleScreeningResult:
            self.callbacks.on_progress(agent_role, f"开始 {task_name}…")
            crew = build_crew(
                agent_names=[agent_role],
                task_names=[task_name],
                agents=self.agents,
                task_map=self.task_map,
                process=Process.sequential,
            )
            # 把 dossier JSON 作为 context 注入
            dossier_json = dossier.model_dump_json(indent=2, ensure_ascii=False)
            crew.kickoff(inputs={"project_input": dossier_json})
            raw = _get_crew_output(crew, task_name)
            result = parse_screening_result(raw, agent_role)
            self.callbacks.on_progress(agent_role, f"判定: {result.result.value} | 置信度: {result.confidence:.0%}")
            return result

        with ThreadPoolExecutor(max_workers=3) as executor:
            futures = {
                executor.submit(_run_single_screening, role, name): role
                for role, name in screening_tasks
            }
            for future in as_completed(futures):
                try:
                    screening_results.append(future.result())
                except Exception as e:
                    role = futures[future]
                    screening_results.append(
                        SingleScreeningResult(
                            agent_role=role,
                            result="红灯",
                            summary=f"执行异常: {e}",
                            risk_flags=["执行异常"],
                            confidence=0,
                        )
                    )
                    self.callbacks.on_progress(role, f"❌ 执行失败: {e}")

        # 红灯判定
        decision = apply_redlines(screening_results)
        screening_path = self._save_json("screening", f"screening_{ts}.json", decision)
        self.callbacks.on_phase_end("初筛", decision)

        if not decision.passed:
            # 红灯 → 淘汰，直接进入终判
            self.callbacks.on_progress("系统", f"❌ 项目初筛淘汰: {decision.rejection_reason}")

            human_prompt = (
                f"项目初筛未通过。\n淘汰原因：{decision.rejection_reason}\n"
                f"详细报告：{screening_path}\n\n"
                "请选择：approve（强行批准）/ reject（确认驳回）/ conditional（附条件通过）"
            )
            human_choice = self.callbacks.on_human_input_required(
                human_prompt,
                {"dossier_path": str(dossier_path), "screening_path": str(screening_path)},
            )

            return self._build_final_decision(
                verdict=human_choice,
                dossier=dossier,
                dossier_path=str(dossier_path),
                screening_path=str(screening_path),
                screening_passed=False,
                ts=ts,
            )

        # ═══════════════════════════════════════════════════
        # 阶段 3: 深度研判 — 7 步串行
        # ═══════════════════════════════════════════════════
        self.callbacks.on_phase_start("深度研判", "7 步串行分析…")

        deep_tasks = [
            ("盘活策划师", "deep_revitalization"),
            ("改造设计师", "deep_design"),
            ("招商运营预测师", "deep_leasing"),
            ("经济模型分析师", "deep_econ_model"),
            ("投资测算师", "deep_investment"),
            ("法务合规审查员", "deep_legal"),
            ("税务融资顾问", "deep_tax_finance"),
        ]

        deep_outputs: dict[str, str] = {}
        for agent_role, task_name in deep_tasks:
            self.callbacks.on_progress(agent_role, f"执行 {task_name}…")
            crew = build_crew(
                agent_names=[agent_role],
                task_names=[task_name],
                agents=self.agents,
                task_map=self.task_map,
                process=Process.sequential,
            )

            # 把前序所有输出作为 context 注入
            prev_context = "\n\n---\n".join(
                f"[{k}]: {v[:1500]}" for k, v in deep_outputs.items()
            )
            inputs = {
                "project_input": dossier.model_dump_json(indent=2, ensure_ascii=False),
                "previous_outputs": prev_context,
            }
            crew.kickoff(inputs=inputs)
            raw = _get_crew_output(crew, task_name)
            deep_outputs[agent_role] = raw
            self.callbacks.on_progress(agent_role, f"✓ 完成（输出 {len(raw)} 字符）")

        # 解析深度研判结果为结构化模型
        bundle = self._parse_deep_dive(deep_outputs)
        deep_dive_path = self._save_json("deep_dive", f"deep_dive_{ts}.json", bundle)
        self.callbacks.on_phase_end("深度研判", bundle)

        # ═══════════════════════════════════════════════════
        # 阶段 4: 投决会辩论
        # ═══════════════════════════════════════════════════
        self.callbacks.on_phase_start("投决会辩论", "跨岗冲突检测 + 共识度评估…")

        # 先运行确定性冲突检测
        agent_memos = {
            "盘活策划师": {
                "assumptions": bundle.revitalization.assumptions if bundle.revitalization else [],
                "risks": bundle.revitalization.risks if bundle.revitalization else [],
            },
            "改造设计师": {
                "assumptions": bundle.design.assumptions if bundle.design else [],
                "risks": bundle.design.risks if bundle.design else [],
            },
            "招商运营预测师": {
                "assumptions": bundle.leasing.assumptions if bundle.leasing else [],
                "risks": bundle.leasing.risks if bundle.leasing else [],
            },
            "经济模型分析师": {
                "assumptions": bundle.econ_model.assumptions if bundle.econ_model else [],
                "risks": bundle.econ_model.risks if bundle.econ_model else [],
            },
            "投资测算师": {
                "assumptions": bundle.investment.assumptions if bundle.investment else [],
                "risks": bundle.investment.risks if bundle.investment else [],
            },
            "法务合规审查员": {
                "assumptions": bundle.legal.assumptions if bundle.legal else [],
                "risks": bundle.legal.risks if bundle.legal else [],
            },
            "税务融资顾问": {
                "assumptions": bundle.tax_finance.assumptions if bundle.tax_finance else [],
                "risks": bundle.tax_finance.risks if bundle.tax_finance else [],
            },
        }

        conflicts, consistency = cross_check_all(agent_memos)

        # 再运行投决委 Agent 辩论
        debate_inputs = {
            "project_input": dossier.model_dump_json(indent=2, ensure_ascii=False),
            "revitalization_assumptions": str(bundle.revitalization.assumptions if bundle.revitalization else []),
            "revitalization_risks": str(bundle.revitalization.risks if bundle.revitalization else []),
            "design_assumptions": str(bundle.design.assumptions if bundle.design else []),
            "design_risks": str(bundle.design.risks if bundle.design else []),
            "leasing_assumptions": str(bundle.leasing.assumptions if bundle.leasing else []),
            "leasing_risks": str(bundle.leasing.risks if bundle.leasing else []),
            "econ_assumptions": str(bundle.econ_model.assumptions if bundle.econ_model else []),
            "econ_risks": str(bundle.econ_model.risks if bundle.econ_model else []),
            "investment_assumptions": str(bundle.investment.assumptions if bundle.investment else []),
            "investment_risks": str(bundle.investment.risks if bundle.investment else []),
            "legal_assumptions": str(bundle.legal.assumptions if bundle.legal else []),
            "legal_risks": str(bundle.legal.risks if bundle.legal else []),
            "tax_assumptions": str(bundle.tax_finance.assumptions if bundle.tax_finance else []),
            "tax_risks": str(bundle.tax_finance.risks if bundle.tax_finance else []),
        }

        debate_crew = build_crew(
            agent_names=["投决委主席"],
            task_names=["debate"],
            agents=self.agents,
            task_map=self.task_map,
            process=Process.sequential,
        )
        debate_result = debate_crew.kickoff(inputs=debate_inputs)
        raw_debate = _get_crew_output(debate_crew, "debate")
        debate_data = _safe_parse_json(raw_debate)

        # 合并确定性冲突检测 + Agent 辩论结果
        try:
            debate_memo = DebateMemo(
                consensus_score=debate_data.get("consensus_score", consistency),
                assumptions_consistency=consistency,
                conflicts=conflicts or [],
                unresolved_issues=debate_data.get("unresolved_issues", []),
                risk_summary=debate_data.get("risk_summary", bundle.all_risks),
                recommendation=debate_data.get("recommendation", ""),
                raw_output=raw_debate,
            )
        except Exception:
            debate_memo = DebateMemo(
                consensus_score=consistency,
                assumptions_consistency=consistency,
                conflicts=conflicts,
                unresolved_issues=[],
                risk_summary=bundle.all_risks,
                recommendation="解析失败，请人工判断",
                raw_output=raw_debate,
            )

        debate_path = self._save_json("debates", f"debate_{ts}.json", debate_memo)
        self.callbacks.on_phase_end("投决会辩论", debate_memo)

        # ═══════════════════════════════════════════════════
        # 阶段 5: 人类终判
        # ═══════════════════════════════════════════════════
        conflicts_text = "\n".join(
            f"• {c.topic}: {c.agent_a} vs {c.agent_b}" for c in debate_memo.conflicts
        ) or "无"
        risks_text = "\n".join(f"• {r}" for r in debate_memo.risk_summary) or "无"

        human_prompt = (
            f"===== 投决会辩论纪要 =====\n"
            f"共识度: {debate_memo.consensus_score:.0%}\n"
            f"假设一致性: {debate_memo.assumptions_consistency:.0%}\n\n"
            f"--- 争议点 ---\n{conflicts_text}\n\n"
            f"--- 未决议题 ---\n"
            + "\n".join(f"• {i}" for i in debate_memo.unresolved_issues)
            + f"\n\n--- 风险清单 ---\n{risks_text}\n\n"
            f"投决委建议: {debate_memo.recommendation}\n\n"
            f"请做最终判定：approve（批准）/ reject（驳回）/ conditional（附条件通过）"
        )

        context = {
            "dossier_path": str(dossier_path),
            "screening_path": str(screening_path),
            "deep_dive_path": str(deep_dive_path),
            "debate_path": str(debate_path),
        }

        human_choice = self.callbacks.on_human_input_required(human_prompt, context)

        return self._build_final_decision(
            verdict=human_choice,
            dossier=dossier,
            dossier_path=str(dossier_path),
            screening_path=str(screening_path),
            deep_dive_path=str(deep_dive_path),
            debate_path=str(debate_path),
            screening_passed=True,
            debate_consensus=debate_memo.consensus_score,
            ts=ts,
        )

    # ── 解析辅助 ──────────────────────────────────────────

    def _parse_deep_dive(self, outputs: dict[str, str]) -> DeepDiveBundle:
        """将深度研判 7 个 Agent 的原始输出解析为 DeepDiveBundle。"""

        def _try_parse(cls, raw: str, **defaults):
            data = _safe_parse_json(raw)
            try:
                return cls(**{**defaults, **{k: v for k, v in data.items() if k in cls.model_fields}})
            except Exception:
                defaults["raw_output"] = raw[:500]
                return cls(**defaults)

        revitalization = _try_parse(
            RevitalizationPlan,
            outputs.get("盘活策划师", "{}"),
            direction="待解析", positioning="待解析",
        )
        design = _try_parse(
            DesignPlan,
            outputs.get("改造设计师", "{}"),
            total_building_area=0, renovation_duration_months=12, capex_estimate_wan=0,
        )
        leasing = _try_parse(
            LeasingProjection,
            outputs.get("招商运营预测师", "{}"),
            total_leasing_area=0, average_rent_py_sqm=0, annual_visitor_projection=0, opex_ratio=0.35,
        )
        econ_model = _try_parse(
            EconModel,
            outputs.get("经济模型分析师", "{}"),
            project_life_years=10, total_investment_wan=0, total_revenue_wan=0,
            total_opex_wan=0, net_cashflow_wan=0,
        )
        investment = _try_parse(
            InvestmentMetrics,
            outputs.get("投资测算师", "{}"),
            irr=0, npv_wan=0, roe=0, payback_years=0,
        )
        legal = _try_parse(
            LegalReview,
            outputs.get("法务合规审查员", "{}"),
            renovation_permit="待解析", fire_safety="待解析", sports_law_compliance="待解析",
        )
        tax_finance = _try_parse(
            TaxFinancePlan,
            outputs.get("税务融资顾问", "{}"),
            special_bonds_eligibility=False, reits_feasibility="待解析", financing_plan="待解析",
        )

        # 汇总所有假设和风险
        all_assumptions = (
            revitalization.assumptions + design.assumptions + leasing.assumptions
            + econ_model.assumptions + investment.assumptions + legal.assumptions
            + tax_finance.assumptions
        )
        all_risks = (
            revitalization.risks + design.risks + leasing.risks
            + econ_model.risks + investment.risks + legal.risks
            + tax_finance.risks
        )

        return DeepDiveBundle(
            revitalization=revitalization,
            design=design,
            leasing=leasing,
            econ_model=econ_model,
            investment=investment,
            legal=legal,
            tax_finance=tax_finance,
            all_assumptions=all_assumptions,
            all_risks=all_risks,
        )

    def _build_final_decision(
        self,
        verdict: str,
        dossier: ProjectDossier,
        dossier_path: str,
        screening_path: str,
        ts: str,
        screening_passed: bool = True,
        deep_dive_path: str = "",
        debate_path: str = "",
        debate_consensus: float = 0,
    ) -> FinalDecision:
        """构建最终投决报告。"""
        verdict_map = {
            "approve": DecisionVerdict.APPROVED,
            "reject": DecisionVerdict.REJECTED,
            "conditional": DecisionVerdict.CONDITIONAL,
        }
        parsed_verdict = verdict_map.get(verdict.lower().strip(), DecisionVerdict.CONDITIONAL)

        decision = FinalDecision(
            verdict=parsed_verdict,
            comment=f"人工判定: {verdict}" if verdict not in verdict_map else "",
            conditions=[],
            decided_at=datetime.now(timezone.utc),
            dossier_id=dossier.project_name,
            screening_passed=screening_passed,
            debate_consensus=debate_consensus,
            dossier_path=dossier_path,
            screening_path=screening_path,
            deep_dive_path=deep_dive_path,
            debate_path=debate_path,
            decision_path="",
        )

        decision_path = self._save_json("decisions", f"decision_{ts}.json", decision)
        decision.decision_path = str(decision_path)

        self.callbacks.on_phase_end("人类终判", decision)
        return decision