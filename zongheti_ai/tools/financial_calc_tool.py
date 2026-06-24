"""财务计算工具：IRR / NPV / ROE / 投资回收期 / 敏感性分析。

纯 Python 确定性计算，供投资测算 Agent 调用。
"""

from __future__ import annotations


def calc_npv(rate: float, cashflows: list[float]) -> float:
    """计算净现值 NPV。

    参数:
        rate: 折现率（如 0.08 表示 8%）
        cashflows: 各期现金流，cashflows[0] 为第 0 期（初始投资，通常为负值）

    返回:
        NPV 值
    """
    return sum(cf / (1 + rate) ** t for t, cf in enumerate(cashflows))


def calc_irr(cashflows: list[float], guess: float = 0.10, tolerance: float = 1e-6, max_iter: int = 1000) -> float:
    """计算内部收益率 IRR（牛顿迭代法）。

    参数:
        cashflows: 各期现金流
        guess: 初始猜测值
        tolerance: 收敛容差
        max_iter: 最大迭代次数

    返回:
        IRR 值
    """
    rate = guess
    for _ in range(max_iter):
        npv = calc_npv(rate, cashflows)
        # 导数：dNPV/dr
        dnpv = sum(-t * cf / (1 + rate) ** (t + 1) for t, cf in enumerate(cashflows))
        if abs(dnpv) < 1e-9:
            break
        rate_new = rate - npv / dnpv
        if abs(rate_new - rate) < tolerance:
            return rate_new
        rate = rate_new
    return rate


def calc_roe(net_profit: float, equity: float) -> float:
    """计算净资产收益率 ROE。

    参数:
        net_profit: 净利润
        equity: 净资产（自有资金投入）

    返回:
        ROE = 净利润 / 净资产
    """
    if equity == 0:
        return 0.0
    return net_profit / equity


def calc_payback_period(cashflows: list[float]) -> float:
    """计算投资回收期（年）。

    参数:
        cashflows: 各期现金流

    返回:
        回收年限
    """
    cumulative = 0.0
    initial_investment = abs(cashflows[0]) if cashflows[0] < 0 else 0
    if initial_investment == 0:
        return 0.0

    for t, cf in enumerate(cashflows):
        cumulative += cf
        if cumulative >= 0:
            # 线性插值
            if t == 0:
                return 0.0
            prev_cumulative = cumulative - cf
            fraction = abs(prev_cumulative) / abs(cf)
            return t - 1 + fraction

    return float("inf")  # 无法回收


def generate_cashflows_10y(
    initial_investment: float,
    annual_revenue: list[float],
    annual_opex_ratio: float,
    subsidy: list[float] | None = None,
    exit_value: float = 0.0,
) -> list[float]:
    """生成 10 年净现金流序列。

    参数:
        initial_investment: 初始投资总额（正值，自动转负）
        annual_revenue: 逐年收入（长度 10 的列表，单位万元）
        annual_opex_ratio: 运营成本占收入比例
        subsidy: 逐年补贴收入（可选，长度 10 的列表）
        exit_value: 第 10 年退出价值

    返回:
        长度 11 的现金流列表 [t0, t1, ..., t10]（万元）
    """
    cashflows = [-abs(initial_investment)]
    for t in range(10):
        revenue = annual_revenue[t] if t < len(annual_revenue) else annual_revenue[-1]
        opex = revenue * annual_opex_ratio
        sub = subsidy[t] if subsidy and t < len(subsidy) else 0
        net = revenue - opex + sub
        if t == 9:  # 第 10 年加入退出价值
            net += exit_value
        cashflows.append(net)
    return cashflows


def sensitivity_analysis(
    cashflows_generator,
    variable_name: str,
    base_value: float,
    scenarios: list[float],
) -> dict:
    """敏感性分析：在不同情景下重新计算 IRR / NPV。

    参数:
        cashflows_generator: 生成现金流的函数，签名为 f(value) -> list[float]
        variable_name: 变量名称
        base_value: 基准值
        scenarios: 要测试的变量值列表

    返回:
        {scenario_value: {"irr": ..., "npv": ...}} 字典
    """
    results = {}
    base_cashflows = cashflows_generator(base_value)
    base_irr = calc_irr(base_cashflows)
    base_npv = calc_npv(0.08, base_cashflows)

    results[variable_name] = {
        "base_value": base_value,
        "base_irr": round(base_irr, 4),
        "base_npv": round(base_npv, 2),
        "scenarios": {},
    }

    for val in scenarios:
        cfs = cashflows_generator(val)
        results[variable_name]["scenarios"][str(val)] = {
            "irr": round(calc_irr(cfs), 4),
            "npv": round(calc_npv(0.08, cfs), 2),
            "irr_change": round(calc_irr(cfs) - base_irr, 4),
        }

    return results