"""角色感知 Mock LLM —— 每个 Agent 返回其角色特定的模拟输出。

用于无需真实 LLM 的情况下跑通流程、验证编排逻辑。
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timezone


class MockLLM:
    """Mock LLM：将提示词截取前 80 字符回显，并在结尾附加时间戳。

    每个角色有独立的 mock 签名，方便调试各 Agent 的输出差异。
    """

    def __init__(self, role: str = "general") -> None:
        self.role = role
        self.model_name = f"mock-{role}"

    def call(self, messages: list[dict], **kwargs) -> str:
        """模拟 LLM 调用——基于角色返回语义合理的模拟输出。"""
        # 提取用户提示文本
        prompt = ""
        for m in messages:
            if m.get("role") == "user":
                prompt += m.get("content", "") + "\n"

        return self._generate_role_response(prompt[:200])

    def _generate_role_response(self, prompt_snippet: str) -> str:
        """各角色生成对应语义的 mock JSON 输出。"""
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        mock_id = random.randint(10000, 99999)

        # ── 通用字段模板 ──
        base = {
            "mock_generated": True,
            "agent_role": self.role,
            "generated_at": ts,
            "mock_id": f"MOCK-{self.role}-{mock_id}",
        }

        # ── 角色映射 ──
        role_map = {
            "前期拓展经理": {
                "project_name": f"体育综合体-{mock_id}",
                "address": "模拟地址：XX省XX市XX区体育中心",
                "land_area_sqm": 50000,
                "building_area_sqm": 35000,
                "land_use_type": "体育用地（A4）",
                "current_status": "闲置中，原为全民健身中心",
                "ownership": "国有出让，权属清晰",
                "planning_conditions": "容积率≤1.5，限高24m",
                "nearby_facilities": ["市体育馆", "游泳馆", "商业综合体"],
                "policy_window": "体育产业扶持政策有效期至2028年",
                "historical_data": {"annual_revenue": 2000000, "annual_visitors": 150000},
                "social_impact": "周边居民支持改造，无环保投诉记录",
                "attachments": [],
                **base,
            },
            "权属尽调员": {
                "result": "绿灯",
                "ownership_clarity": "权属清晰，证照齐全",
                "mortgage_status": "无抵押",
                "seizure_status": "无查封",
                "lease_status": "无长期租约",
                "risk_flags": [],
                "confidence": 0.85,
                **base,
            },
            "政策规划筛查员": {
                "result": "绿灯",
                "land_planning_compliance": "符合体育用地规划",
                "zoning_adjustment_needed": False,
                "policy_support": "享受体育产业专项补贴",
                "risk_flags": [],
                "confidence": 0.90,
                **base,
            },
            "市场风险分析师": {
                "result": "黄灯",
                "competition_analysis": "3km 内无同类体育综合体",
                "resident_support": "周边居民支持率达 75%",
                "merchant_intent": "已有 5 家体育品牌表达入驻意愿",
                "environmental_risk": "无噪音投诉历史",
                "risk_flags": ["周边商业体量饱和，招商竞争压力中等"],
                "confidence": 0.72,
                **base,
            },
            "盘活策划师": {
                "revitalization_direction": "升级为体育培训+零售综合体",
                "positioning": "区域级体育生活中心",
                "target_users": "家庭客群、青少年培训、白领健身",
                "business_mix": {
                    "sports_training": "30%",
                    "retail": "25%",
                    "fitness": "20%",
                    "food_beverage": "15%",
                    "other": "10%",
                },
                "key_features": ["引入电竞馆", "屋顶运动公园", "亲子运动区"],
                "assumptions": ["居民健身消费年增 10%", "体育培训刚性需求"],
                "risks": ["电竞馆消防审批不确定性"],
                **base,
            },
            "改造设计师": {
                "total_building_area": 35000,
                "area_breakdown": {
                    "sports_training": 10500,
                    "retail": 8750,
                    "fitness": 7000,
                    "food_beverage": 5250,
                    "public_area": 3500,
                },
                "renovation_duration_months": 14,
                "capex_estimate_wan": 8500,
                "design_features": ["双层动线", "下沉广场", "绿色建筑二星"],
                "assumptions": ["建筑结构无需加固", "管线可利旧70%"],
                "risks": ["地下空间改造可能超出预算 15%"],
                **base,
            },
            "招商运营预测师": {
                "total_leasing_area": 28000,
                "projected_occupancy": {
                    "y1": 0.45,
                    "y2": 0.70,
                    "y3": 0.85,
                    "stabilized": 0.92,
                },
                "average_rent_py_sqm": 180,
                "annual_visitor_projection": 800000,
                "opex_ratio": 0.35,
                "assumptions": ["周边 3km 人口 25 万", "体育消费年增 10%"],
                "risks": ["品牌招商去化可能低于预期 20%"],
                **base,
            },
            "经济模型分析师": {
                "project_life_years": 10,
                "total_investment_wan": 12000,
                "total_revenue_wan": 35000,
                "total_opex_wan": 12000,
                "net_cashflow_wan": 11000,
                "subsidy_wan": 2000,
                "exit_value_wan": 8000,
                "assumptions": ["折现率 8%", "租金年增 3%", "运营成本年增 2%"],
                "risks": ["补贴政策退坡风险"],
                **base,
            },
            "投资测算师": {
                "irr": 0.125,
                "npv_wan": 3200,
                "roe": 0.18,
                "payback_years": 6.5,
                "sensitivity": {
                    "best_case_irr": 0.18,
                    "worst_case_irr": 0.06,
                    "key_variable": "出租率",
                },
                "assumptions": ["折现率 8%", "融资成本 5%", "自有资金比例 30%"],
                "risks": ["出租率低于 70% 时 IRR 降至 6%"],
                **base,
            },
            "法务合规审查员": {
                "renovation_permit": "需申请改造规划许可",
                "fire_safety": "需升级至最新消防规范",
                "sports_law_compliance": "符合《体育法》及地方体育设施条例",
                "legal_risks": ["改造期间临时用地许可需提前 3 个月申请"],
                "recommended_actions": ["聘请体育建筑专项律师", "提前与消防部门沟通"],
                "assumptions": ["现行法规稳定"],
                "risks": ["消防升级成本可能超预期"],
                **base,
            },
            "税务融资顾问": {
                "tax_incentives": [
                    "体育场馆房产税减半",
                    "体育培训收入增值税简易征收 3%",
                ],
                "special_bonds_eligibility": True,
                "reits_feasibility": "运营 3 年后可考虑",
                "financing_plan": "自有资金30% + 银行贷50% + 专项债20%",
                "assumptions": ["体育产业税收优惠持续有效"],
                "risks": ["专项债审批周期不确定"],
                **base,
            },
            "投决委主席": {
                "consensus_score": 0.78,
                "conflicts_found": [
                    {
                        "topic": "出租率预测",
                        "agent_a": "招商运营预测师（预估 92%）",
                        "agent_b": "投资测算师（认为实际可能 70%）",
                        "resolution": "建议以 75% 为基准重新测算",
                    },
                ],
                "unresolved_issues": ["电竞馆消防审批路径尚不明确"],
                "recommendation": "附条件通过——需补充消防审批时间表",
                "assumptions_consistency": 0.82,
                **base,
            },
        }

        result = role_map.get(self.role, {"response": f"[Mock:{self.role}] {prompt_snippet[:100]}", **base})

        return json.dumps(result, ensure_ascii=False, indent=2)

    def __repr__(self) -> str:
        return f"MockLLM(role={self.role})"