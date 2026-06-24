"""Streamlit UI 页面组件：各阶段的展示面板。

供 streamlit_app.py 调用，不独立运行。
"""

from __future__ import annotations

import streamlit as st


def render_project_form() -> str:
    """渲染项目信息输入表单，返回用户输入的项目描述文本。"""
    st.header("🏟️ 项目信息录入")

    with st.form("project_form"):
        project_name = st.text_input("项目名称", placeholder="例如：XX市体育中心")
        address = st.text_input("项目地址", placeholder="例如：XX省XX市XX区")
        building_area = st.text_input("建筑面积（㎡）", placeholder="例如：35000")
        current_status = st.text_input("现状用途", placeholder="例如：闲置中 / 运营中")
        land_type = st.text_input("土地性质", placeholder="例如：体育用地（A4）")
        notes = st.text_area("补充说明", placeholder="任何额外信息…", height=100)

        uploaded_files = st.file_uploader(
            "上传附件（PDF/Excel/文本）",
            type=["pdf", "xlsx", "xls", "txt", "md"],
            accept_multiple_files=True,
        )

        submitted = st.form_submit_button("🚀 开始分析", use_container_width=True)

    if submitted:
        # 组装项目描述
        parts = [f"项目名称: {project_name}"]
        if address:
            parts.append(f"地址: {address}")
        if building_area:
            parts.append(f"建筑面积: {building_area}㎡")
        if current_status:
            parts.append(f"现状用途: {current_status}")
        if land_type:
            parts.append(f"土地性质: {land_type}")
        if notes:
            parts.append(f"补充说明: {notes}")

        if uploaded_files:
            from zongheti_ai.tools.file_upload_parser import parse_file

            file_texts = []
            for uf in uploaded_files:
                # 保存临时文件再解析
                import tempfile
                from pathlib import Path

                with tempfile.NamedTemporaryFile(
                    delete=False, suffix=Path(uf.name).suffix
                ) as tmp:
                    tmp.write(uf.getvalue())
                    tmp_path = tmp.name
                parsed = parse_file(tmp_path)
                file_texts.append(f"[附件: {uf.name}]\n{parsed}")

            parts.append("\n--- 附件内容 ---\n" + "\n\n".join(file_texts))

        return "\n".join(parts)

    return ""


def render_dossier_panel(dossier: dict) -> None:
    """渲染项目档案面板。"""
    st.subheader("📋 项目档案")

    col1, col2 = st.columns(2)
    with col1:
        st.metric("项目名称", dossier.get("project_name", "-"))
        st.metric("建筑面积", f"{dossier.get('building_area_sqm', '-')} ㎡")
        st.metric("土地性质", dossier.get("land_use_type", "-"))
    with col2:
        st.metric("地址", dossier.get("address", "-"))
        st.metric("现状用途", dossier.get("current_status", "-"))
        st.metric("权属情况", dossier.get("ownership", "-"))


def render_screening_results(decision) -> None:
    """渲染初筛结果（红黄绿灯卡片）。"""
    st.subheader("🚦 初筛结果")

    if not decision.passed:
        st.error(f"❌ 项目淘汰\n\n{decision.rejection_reason}")
        return

    st.success("✅ 通过初筛")

    cols = st.columns(3)
    light_colors = {"红灯": "red", "黄灯": "orange", "绿灯": "green"}
    light_emojis = {"红灯": "🔴", "黄灯": "🟡", "绿灯": "🟢"}

    for i, r in enumerate(decision.results):
        with cols[i]:
            light = r.result.value if hasattr(r.result, "value") else str(r.result)
            emoji = light_emojis.get(light, "⚪")
            color = light_colors.get(light, "grey")
            st.markdown(f"### {emoji} {r.agent_role}")
            st.markdown(f"**:{color}[{light}]** 置信度: {r.confidence:.0%}")
            st.caption(r.summary)
            if r.risk_flags:
                for flag in r.risk_flags:
                    st.warning(flag)


def render_deep_dive_progress(agent_name: str, finished: bool) -> None:
    """渲染深度研判各步骤的进度指示器。"""
    if finished:
        st.success(f"✅ {agent_name} 完成")
    else:
        st.info(f"⏳ {agent_name} 分析中…")


def render_debate_panel(memo) -> None:
    """渲染投决会辩论面板。"""
    st.subheader("🏛️ 投决会辩论")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("共识度", f"{memo.consensus_score:.0%}")
    with col2:
        st.metric("假设一致性", f"{memo.assumptions_consistency:.0%}")
    with col3:
        st.metric("冲突数", len(memo.conflicts))

    if memo.conflicts:
        st.markdown("### ⚠️ 争议点")
        for c in memo.conflicts:
            with st.expander(f"**{c.topic}**", expanded=True):
                st.markdown(f"**{c.agent_a}**")
                st.markdown(f"vs **{c.agent_b}**")
                if c.resolution:
                    st.info(f"建议: {c.resolution}")

    if memo.unresolved_issues:
        st.markdown("### ❓ 未决议题")
        for issue in memo.unresolved_issues:
            st.warning(issue)

    st.markdown("### 📊 风险清单")
    for risk in memo.risk_summary:
        st.markdown(f"- {risk}")

    st.info(f"**投决委建议**: {memo.recommendation}")


def render_decision_panel() -> str:
    """渲染人类终判面板，返回用户决策。"""
    st.subheader("👨‍💼 最终判定")

    verdict = st.radio(
        "请选择最终判定",
        ["approve（批准）", "reject（驳回）", "conditional（附条件通过）"],
        index=2,
    )

    comment = st.text_area("判定意见（可选）", placeholder="补充说明…")

    conditions = ""
    if "conditional" in verdict:
        conditions = st.text_area("附加条件", placeholder="例如：需补充消防审批时间表")

    if st.button("✅ 确认提交", use_container_width=True):
        key = verdict.split("（")[0]
        return key

    return ""