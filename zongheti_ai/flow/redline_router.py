"""红灯阈值路由：判定初筛结果是否通过，输出淘汰或放行决策。

纯确定性的文本比对逻辑，不依赖 LLM。
"""

from __future__ import annotations

from zongheti_ai.models.screening import ScreeningDecision, SingleScreeningResult, TrafficLight


def apply_redlines(
    results: list[SingleScreeningResult],
) -> ScreeningDecision:
    """对初筛结果应用红灯判定规则。

    规则：任一 Agent 返回红灯 → 项目淘汰。
    全部绿灯 → 通过。
    有黄灯但无红灯 → 通过（标记关注项）。

    参数:
        results: 3 个并行初筛 Agent 的判定结果

    返回:
        ScreeningDecision（包含通过/淘汰及详情）
    """
    red_results: list[SingleScreeningResult] = []
    yellow_results: list[SingleScreeningResult] = []
    green_results: list[SingleScreeningResult] = []

    for r in results:
        if r.result == TrafficLight.RED:
            red_results.append(r)
        elif r.result == TrafficLight.YELLOW:
            yellow_results.append(r)
        else:
            green_results.append(r)

    if red_results:
        # 任一红灯 → 淘汰
        reasons = [f"[{r.agent_role}] {r.summary}" for r in red_results]
        rejection_reason = "初筛淘汰：\n" + "\n".join(reasons)

        return ScreeningDecision(
            passed=False,
            results=results,
            rejection_reason=rejection_reason,
            summary=f"发现 {len(red_results)} 项红灯，项目淘汰",
        )

    # 全部绿灯或有黄灯但无红灯 → 通过
    flag_count = len(yellow_results)
    if flag_count > 0:
        flags = [f"[{r.agent_role}] {r.summary}" for r in yellow_results]
        summary = f"通过初筛（{len(green_results)} 绿灯 + {flag_count} 黄灯关注项）\n关注项：\n" + "\n".join(flags)
    else:
        summary = f"通过初筛（{len(green_results)} 全绿灯）"

    return ScreeningDecision(
        passed=True,
        results=results,
        rejection_reason="",
        summary=summary,
    )


def parse_screening_result(raw_json: str, agent_role: str) -> SingleScreeningResult:
    """从 Agent 原始 JSON 输出解析初筛判定结果。

    参数:
        raw_json: Agent 输出的 JSON 字符串
        agent_role: Agent 角色名称

    返回:
        标准化的 SingleScreeningResult
    """
    import json

    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError:
        # 如果 JSON 解析失败，尝试从文本中提取关键词
        return SingleScreeningResult(
            agent_role=agent_role,
            result=_guess_light(raw_json),
            summary="JSON 解析失败，从文本推理判定",
            risk_flags=["输出格式异常"],
            confidence=0.5,
            detail=raw_json[:500],
            raw_output=raw_json,
        )

    result_str = data.get("result", "")
    result = _parse_light(result_str)

    return SingleScreeningResult(
        agent_role=agent_role,
        result=result,
        summary=data.get("summary", data.get("ownership_clarity", result_str)),
        risk_flags=data.get("risk_flags", []),
        confidence=data.get("confidence", 0.5),
        detail=str(data),
        raw_output=raw_json,
    )


def _parse_light(text: str) -> TrafficLight:
    """将文本转换为 TrafficLight 枚举。"""
    text_lower = text.lower()
    if "红灯" in text_lower or "red" in text_lower:
        return TrafficLight.RED
    if "黄灯" in text_lower or "yellow" in text_lower:
        return TrafficLight.YELLOW
    return TrafficLight.GREEN


def _guess_light(text: str) -> TrafficLight:
    """从模糊文本中猜测红黄绿灯。"""
    text_lower = text.lower()
    if any(w in text_lower for w in ["严重", "不通过", "否决", "禁止", "查封", "不符"]):
        return TrafficLight.RED
    if any(w in text_lower for w in ["风险", "注意", "关注", "有条件", "部分"]):
        return TrafficLight.YELLOW
    return TrafficLight.GREEN