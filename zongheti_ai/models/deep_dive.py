"""深度研判阶段：7 个串行 Agent 的输出模型。"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class RevitalizationPlan(BaseModel):
    """盘活方案策划 — Agent 5 产出."""
    direction: str = Field(description="盘活方向")
    positioning: str = Field(description="定位描述")
    target_users: list[str] = Field(default_factory=list, description="目标客群")
    business_mix: dict[str, str] = Field(default_factory=dict, description="业态配比")
    key_features: list[str] = Field(default_factory=list, description="核心亮点")
    assumptions: list[str] = Field(default_factory=list, description="关键假设")
    risks: list[str] = Field(default_factory=list, description="风险点")
    raw_output: str = Field(default="", description="Agent 原始输出")


class DesignPlan(BaseModel):
    """改造设计方案 — Agent 6 产出."""
    total_building_area: float = Field(description="总建筑面积（㎡）")
    area_breakdown: dict[str, float] = Field(default_factory=dict, description="面积拆分")
    renovation_duration_months: int = Field(description="改造周期（月）")
    capex_estimate_wan: float = Field(description="CAPEX 估算（万元）")
    design_features: list[str] = Field(default_factory=list, description="设计亮点")
    assumptions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    raw_output: str = Field(default="")


class LeasingProjection(BaseModel):
    """招商运营预测 — Agent 7 产出."""
    total_leasing_area: float = Field(description="可租赁面积（㎡）")
    projected_occupancy: dict[str, float] = Field(default_factory=dict, description="各年出租率")
    average_rent_py_sqm: float = Field(description="年均租金（元/㎡）")
    annual_visitor_projection: int = Field(description="年客流预估")
    opex_ratio: float = Field(description="运营成本占比")
    assumptions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    raw_output: str = Field(default="")


class EconModel(BaseModel):
    """经济平衡模型 — Agent 8 产出."""
    project_life_years: int = Field(description="项目生命周期（年）")
    total_investment_wan: float = Field(description="总投资（万元）")
    total_revenue_wan: float = Field(description="总收入（万元）")
    total_opex_wan: float = Field(description="总运营成本（万元）")
    net_cashflow_wan: float = Field(description="净现金流（万元）")
    subsidy_wan: float = Field(default=0, description="补贴收入（万元）")
    exit_value_wan: float = Field(default=0, description="退出价值（万元）")
    cashflow_by_year: dict[str, float] = Field(default_factory=dict, description="逐年现金流")
    assumptions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    raw_output: str = Field(default="")


class InvestmentMetrics(BaseModel):
    """投资测算 — Agent 9 产出."""
    irr: float = Field(description="内部收益率 IRR")
    npv_wan: float = Field(description="净现值 NPV（万元）")
    roe: float = Field(description="净资产收益率 ROE")
    payback_years: float = Field(description="投资回收期（年）")
    sensitivity: dict = Field(default_factory=dict, description="敏感性分析")
    wacc: Optional[float] = Field(default=None, description="加权平均资本成本")
    assumptions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    raw_output: str = Field(default="")


class LegalReview(BaseModel):
    """法务合规审查 — Agent 10 产出."""
    renovation_permit: str = Field(description="改造许可评估")
    fire_safety: str = Field(description="消防合规评估")
    sports_law_compliance: str = Field(description="体育专项法规合规评估")
    legal_risks: list[str] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    raw_output: str = Field(default="")


class TaxFinancePlan(BaseModel):
    """税务与融资方案 — Agent 11 产出."""
    tax_incentives: list[str] = Field(default_factory=list, description="可享受税收优惠")
    special_bonds_eligibility: bool = Field(default=False, description="专项债资格")
    reits_feasibility: str = Field(default="", description="REITs 可行性评估")
    financing_plan: str = Field(default="", description="融资方案建议")
    assumptions: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    raw_output: str = Field(default="")


class DeepDiveBundle(BaseModel):
    """深度研判完整产出包."""
    dossier_id: str = Field(default="", description="关联的项目档案 ID")
    revitalization: Optional[RevitalizationPlan] = None
    design: Optional[DesignPlan] = None
    leasing: Optional[LeasingProjection] = None
    econ_model: Optional[EconModel] = None
    investment: Optional[InvestmentMetrics] = None
    legal: Optional[LegalReview] = None
    tax_finance: Optional[TaxFinancePlan] = None
    all_assumptions: list[str] = Field(default_factory=list, description="汇总所有 Agent 的假设")
    all_risks: list[str] = Field(default_factory=list, description="汇总所有 Agent 的风险")