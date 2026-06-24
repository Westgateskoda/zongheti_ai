"""跨岗冲突检测工具：比对各 Agent 的备忘录，发现假设矛盾、数据不一致。

确定性文本比对逻辑，供投决委主席 Agent 在辩论阶段使用。
"""

from __future__ import annotations

from difflib import SequenceMatcher

from zongheti_ai.models.debate import ConflictItem


# ── 相似度阈值：超过此值视为「潜在冗余/一致」 ──
SIMILARITY_THRESHOLD = 0.85


def compare_hypotheses(
    agent_a_name: str,
    agent_a_items: list[str],
    agent_b_name: str,
    agent_b_items: list[str],
) -> list[ConflictItem]:
    """比对两个 Agent 的假设列表，寻找冲突。

    策略：
    1. 对每一项计算文本相似度
    2. 高相似但内容矛盾 → 冲突
    3. 语义对立关键词检测（租金高 vs 低、出租率高 vs 低 等）

    参数:
        agent_a_name: Agent A 名称
        agent_a_items: Agent A 的假设/风险列表
        agent_b_name: Agent B 名称
        agent_b_items: Agent B 的假设/风险列表

    返回:
        ConflictItem 列表
    """
    conflicts: list[ConflictItem] = []

    # 对立词对检测
    opposite_pairs = [
        (["高", "增长", "上升", "提高"], ["低", "下降", "降低", "减少"]),
        (["乐观", "看好"], ["悲观", "看空"]),
        (["可行", "无障碍"], ["不可行", "有障碍", "困难"]),
    ]

    for a_item in agent_a_items:
        for b_item in agent_b_items:
            sim = SequenceMatcher(None, a_item.lower(), b_item.lower()).ratio()

            # 相似度高 → 可能讨论同一话题
            if sim > 0.5:
                # 检测是否存在数值或趋势对立
                has_opposite = False
                for pos_words, neg_words in opposite_pairs:
                    a_positive = any(w in a_item for w in pos_words)
                    a_negative = any(w in a_item for w in neg_words)
                    b_positive = any(w in b_item for w in pos_words)
                    b_negative = any(w in b_item for w in neg_words)

                    if (a_positive and b_negative) or (a_negative and b_positive):
                        has_opposite = True
                        break

                if has_opposite:
                    conflicts.append(
                        ConflictItem(
                            topic=f"假设/结论对立（相似度 {sim:.0%}）",
                            agent_a=f"{agent_a_name}：{a_item}",
                            agent_b=f"{agent_b_name}：{b_item}",
                            detail=f"两方对同一议题给出相反判断，需人类裁决",
                        )
                    )

    return conflicts


def cross_check_all(
    agent_memos: dict[str, dict[str, list[str]]],
) -> tuple[list[ConflictItem], float]:
    """对所有 Agent 的备忘录进行全量交叉比对。

    参数:
        agent_memos: {
            "Agent名称": {
                "assumptions": [...],
                "risks": [...]
            }
        }

    返回:
        (所有冲突列表, 假设一致性评分 0-1)
    """
    agent_names = list(agent_memos.keys())
    all_conflicts: list[ConflictItem] = []

    # 两两交叉比对假设
    total_pairs = 0
    conflict_pairs = 0
    for i in range(len(agent_names)):
        for j in range(i + 1, len(agent_names)):
            a = agent_names[i]
            b = agent_names[j]
            a_assumptions = agent_memos[a].get("assumptions", [])
            b_assumptions = agent_memos[b].get("assumptions", [])
            a_risks = agent_memos[b].get("risks", [])
            b_risks = agent_memos[b].get("risks", [])

            # 比对假设
            conflicts = compare_hypotheses(a, a_assumptions, b, b_assumptions)
            all_conflicts.extend(conflicts)

            total_pairs += 1
            if conflicts:
                conflict_pairs += 1

            # 比对风险
            risk_conflicts = compare_hypotheses(a, a_risks, b, b_risks)
            all_conflicts.extend(risk_conflicts)

    # 假设一致性评分：无冲突的对数 / 总对数
    if total_pairs == 0:
        consistency = 0.5
    else:
        consistency = 1.0 - (conflict_pairs / total_pairs)

    return all_conflicts, consistency