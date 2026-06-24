"""人类终判阶段模型。"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class DecisionVerdict(str, Enum):
    APPROVED = "批准"
    REJECTED = "驳回"
    CONDITIONAL = "附条件通过"


class FinalDecision(BaseModel):
    """人类终判结果."""
    verdict: DecisionVerdict = Field(description="最终判定")
    comment: str = Field(default="", description="人工备注 / 修改意见")
    conditions: list[str] = Field(default_factory=list, description="附加条件（附条件通过时）")
    decided_by: str = Field(default="业务专家", description="决策人")
    decided_at: Optional[datetime] = Field(default=None, description="决策时间")

    # ── 完整上下文引用 ──
    dossier_id: str = Field(default="", description="项目档案 ID")
    screening_passed: bool = Field(default=False, description="初筛是否通过")
    debate_consensus: float = Field(default=0, description="投决委共识度")

    # ── 输出路径 ──
    dossier_path: str = Field(default="", description="项目档案 JSON 路径")
    screening_path: str = Field(default="", description="初筛报告路径")
    deep_dive_path: str = Field(default="", description="深度研判报告路径")
    debate_path: str = Field(default="", description="辩论纪要路径")
    decision_path: str = Field(default="", description="最终投决报告路径")