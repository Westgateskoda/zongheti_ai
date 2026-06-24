"""Streamlit Web UI 入口 — 体育综合体资产盘活投资决策系统。

启动方式:
    streamlit run streamlit_app.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

# 确保项目根目录在 path 中
sys.path.insert(0, str(Path(__file__).resolve().parent))

# ── 页面配置 ──────────────────────────────────────────────
st.set_page_config(
    page_title="资产盘活投资决策系统",
    page_icon="🏟️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ═══════════════════════════════════════════════════════════
# Streamlit 回调实现
# ═══════════════════════════════════════════════════════════

class StreamlitCallbacks:
    """将 Flow Engine 回调映射为 Streamlit UI 组件。"""

    def __init__(self) -> None:
        self.progress_container = st.empty()
        self.status_container = st.empty()

    def on_phase_start(self, phase_name: str, description: str) -> None:
        st.markdown(f"### 📌 {phase_name}")
        st.caption(description)

    def on_phase_end(self, phase_name: str, result: object | None) -> None:
        from zongheti_ai.ui.streamlit_pages import (
            render_debate_panel,
            render_dossier_panel,
            render_screening_results,
        )

        if phase_name == "前期拓展" and result:
            data = json.loads(result.model_dump_json()) if hasattr(result, "model_dump_json") else {}
            render_dossier_panel(data)

        elif phase_name == "初筛" and result:
            render_screening_results(result)

        elif phase_name == "投决会辩论" and result:
            render_debate_panel(result)

        elif phase_name == "人类终判" and result:
            verdict = result.verdict.value if hasattr(result.verdict, "value") else str(result.verdict)
            if "批准" in verdict:
                st.balloons()
                st.success(f"🎉 最终判定: {verdict}")
            elif "驳回" in verdict:
                st.error(f"🔴 最终判定: {verdict}")
            else:
                st.warning(f"🟡 最终判定: {verdict}")

            if hasattr(result, "comment") and result.comment:
                st.info(f"判定意见: {result.comment}")

    def on_progress(self, agent_name: str, message: str) -> None:
        with self.status_container.container():
            st.caption(f"[{agent_name}] {message}")

    def on_human_input_required(self, prompt: str, context: dict) -> str:
        """渲染人类终判面板，等待用户交互。"""
        from zongheti_ai.ui.streamlit_pages import render_decision_panel

        st.markdown("---")
        st.info(prompt.replace("\n", "\n\n"))

        verdict = render_decision_panel()

        if verdict:
            return verdict

        # 如果还没提交，暂停。Streamlit 会在下次 rerun 时继续
        st.stop()
        return "conditional"  # unreachable


# ═══════════════════════════════════════════════════════════
# 主界面
# ═══════════════════════════════════════════════════════════

st.title("🏟️ 体育综合体资产盘活投资决策系统")
st.caption("基于多智能体协作的漏斗式投资决策辅助工具")

# ── 侧边栏 ────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ 系统配置")

    # 产业线选择
    import yaml

    config_path = Path(__file__).resolve().parent / "config" / "business_line.yaml"
    with open(config_path, encoding="utf-8") as f:
        biz_config = yaml.safe_load(f)

    display_names = biz_config.get("display_names", {})
    current_industry = biz_config.get("industry", "sports_complex")
    industry_options = list(display_names.keys())
    selected_industry = st.selectbox(
        "产业方向",
        industry_options,
        index=industry_options.index(current_industry) if current_industry in industry_options else 0,
        format_func=lambda x: display_names.get(x, x),
    )

    st.divider()

    st.header("📂 关于")
    st.markdown(
        """
        **功能**：
        - 前期拓展 → 资料收集
        - 初筛 → 红黄绿灯判定
        - 深度研判 → 7 步分析
        - 投决会 → 辩论+冲突检测
        - 人类终判 → 拍板

        **扩展产业**：[`config/business_line.yaml`](config/business_line.yaml)
        """
    )

# ── 主区域 ────────────────────────────────────────────────

# 使用 session_state 保持状态
if "project_input" not in st.session_state:
    st.session_state.project_input = ""
if "flow_started" not in st.session_state:
    st.session_state.flow_started = False

from zongheti_ai.ui.streamlit_pages import render_project_form

if not st.session_state.flow_started:
    project_input = render_project_form()
    if project_input:
        st.session_state.project_input = project_input
        st.session_state.flow_started = True
        st.rerun()

else:
    # 运行流程
    st.markdown(f"**项目描述**: {st.session_state.project_input[:200]}…")

    if "flow_result" not in st.session_state:
        from zongheti_ai.flow.engine import FlowEngine

        callbacks = StreamlitCallbacks()
        engine = FlowEngine(callbacks=callbacks)

        with st.spinner("⏳ 引擎运行中…"):
            try:
                decision = engine.run(st.session_state.project_input)
                st.session_state.flow_result = decision
                st.session_state.flow_success = True
            except Exception as e:
                st.error(f"流程异常: {e}")
                import traceback

                st.code(traceback.format_exc())
                st.session_state.flow_success = False

    # 重置按钮
    if st.button("🔄 分析新项目", use_container_width=True):
        st.session_state.flow_started = False
        st.session_state.project_input = ""
        st.session_state.flow_result = None
        st.rerun()