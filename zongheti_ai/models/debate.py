"""投决会辩论阶段模型。"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ConflictItem(BaseModel):
    """跨岗假设冲突项."""
    topic: str = Field(description="冲突议题")
    agent_a: str = Field(description="Agent A 的立场")
    agent_b: str = Field(description="Agent B 的立场")
    detail: str = Field(default="", description="冲突详情")
    resolution: str = Field(default="", description="建议解决方案")


class DebateMemo(BaseModel):
    """投决会辩论纪要."""
    consensus_score: float = Field(ge=0, le=1, description="共识度评分 0-1")
    assumptions_consistency: float = Field(ge=0, le=1, description="假设一致性 0-1")
    conflicts: list[ConflictItem] = Field(default_factory=list, description="发现的跨岗冲突")
    unresolved_issues: list[str] = Field(default_factory=list, description="未决议题")
    risk_summary: list[str] = Field(default_factory=list, description="汇总风险清单")
    recommendation: str = Field(default="", description="投决委建议")
    raw_output: str = Field(default="", description="Agent 原始输出")