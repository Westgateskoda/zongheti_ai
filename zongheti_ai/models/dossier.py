"""前期拓展产出：结构化项目档案（ProjectDossier）。"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class HistoricalData(BaseModel):
    """历史运营数据."""
    annual_revenue: Optional[float] = Field(default=None, description="年营收（万元）")
    annual_visitors: Optional[int] = Field(default=None, description="年客流（人次）")
    annual_cost: Optional[float] = Field(default=None, description="年运营成本（万元）")


class ProjectDossier(BaseModel):
    """体育综合体项目档案——前期拓展 Agent 的最终输出."""

    # ── 基础信息 ──
    project_name: str = Field(description="项目名称")
    address: str = Field(description="项目地址")
    province: Optional[str] = Field(default=None, description="省份")
    city: Optional[str] = Field(default=None, description="城市")

    # ── 物理参数 ──
    land_area_sqm: Optional[float] = Field(default=None, description="土地面积（㎡）")
    building_area_sqm: Optional[float] = Field(default=None, description="建筑面积（㎡）")
    floor_count: Optional[int] = Field(default=None, description="层数")
    build_year: Optional[int] = Field(default=None, description="建成年份")

    # ── 权属与用途 ──
    land_use_type: Optional[str] = Field(default=None, description="土地性质")
    current_status: Optional[str] = Field(default=None, description="现状用途")
    ownership: Optional[str] = Field(default=None, description="权属情况")

    # ── 规划条件 ──
    planning_conditions: Optional[str] = Field(default=None, description="规划条件")
    zoning: Optional[str] = Field(default=None, description="控规分区")

    # ── 市场环境 ──
    nearby_facilities: list[str] = Field(default_factory=list, description="周边体育设施分布")
    nearby_competitors: list[str] = Field(default_factory=list, description="周边同类竞品")

    # ── 政策环境 ──
    policy_window: Optional[str] = Field(default=None, description="政策窗口（体育产业扶持政策等）")

    # ── 历史数据 ──
    historical_data: Optional[HistoricalData] = Field(default=None, description="历史运营数据")

    # ── 社会影响 ──
    social_impact: Optional[str] = Field(default=None, description="周边居民意见")
    environmental_requirements: Optional[str] = Field(default=None, description="环保要求")

    # ── 附件 ──
    attachments: list[str] = Field(default_factory=list, description="附件文件路径列表")

    # ── 元数据 ──
    source_urls: list[str] = Field(default_factory=list, description="资料来源URL")
    collected_at: Optional[datetime] = Field(default=None, description="资料收集时间")

    class Config:
        json_schema_extra = {
            "example": {
                "project_name": "XX市体育中心",
                "address": "XX省XX市XX区体育东路1号",
                "land_area_sqm": 50000,
                "building_area_sqm": 35000,
                "land_use_type": "体育用地（A4）",
                "current_status": "闲置",
                "ownership": "国有出让",
            }
        }