"""初筛阶段：红黄绿灯判定模型。"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class TrafficLight(str, Enum):
    """红黄绿灯."""
    RED = "红灯"       # 淘汰
    YELLOW = "黄灯"    # 关注
    GREEN = "绿灯"     # 通过


class SingleScreeningResult(BaseModel):
    """单个初筛维度的判定结果."""
    agent_role: str = Field(description="初筛 Agent 角色名称")
    result: TrafficLight = Field(description="红黄绿灯判定")
    summary: str = Field(description="判定摘要")
    risk_flags: list[str] = Field(default_factory=list, description="风险标记列表")
    confidence: float = Field(default=0.8, ge=0, le=1, description="置信度")
    detail: str = Field(default="", description="详细分析文本")
    raw_output: str = Field(default="", description="Agent 原始输出（JSON 字符串）")


class ScreeningDecision(BaseModel):
    """初筛汇总决策."""
    passed: bool = Field(description="是否通过初筛")
    results: list[SingleScreeningResult] = Field(default_factory=list)
    rejection_reason: str = Field(default="", description="淘汰原因（若未通过）")
    summary: str = Field(default="", description="初筛总览摘要")


class RedLineConfig(BaseModel):
    """红灯阈值配置（从 redlines.yaml 反序列化）."""
    rules: dict[str, str] = Field(default_factory=dict, description="各维度的红灯判定规则")