"""
组合优化：目标函数与约束分离，CVXPy 求解
输入：预期收益（或信号）、协方差、约束；输出：资产权重。
"""
from dataclasses import dataclass, field
from typing import Any, Optional

import numpy as np
import pandas as pd
import cvxpy as cp


@dataclass
class PortfolioOptimizationConfig:
    """组合优化配置：目标类型、风险厌恶、约束列表。"""
    objective: str = "max_sharpe"  # max_sharpe | min_vol | max_return | mean_variance
    risk_aversion: float = 1.0
    max_weight: Optional[float] = 1.0
    min_weight: Optional[float] = 0.0
    long_only: bool = True
    sum_to_one: bool = True
    sector_limits: Optional[dict[str, float]] = None  # sector -> max weight
    asset_limits: Optional[dict[str, tuple[float, float]]] = None  # asset -> (min, max)


def optimize_weights(
    expected_returns: pd.Series,
    cov_matrix: pd.DataFrame,
    config: Optional[PortfolioOptimizationConfig] = None,
) -> pd.Series:
    """
    单期优化：给定预期收益与协方差矩阵，返回资产权重。
    与回测引擎约定：按日调用得到当日目标权重。
    """
    config = config or PortfolioOptimizationConfig()
    assets = expected_returns.dropna().index.intersection(cov_matrix.index)
    if len(assets) == 0:
        return pd.Series(dtype=float)
    mu = expected_returns.reindex(assets).fillna(0).values
    sigma = cov_matrix.reindex(index=assets, columns=assets).fillna(0).values
    n = len(assets)
    if n == 0:
        return pd.Series(dtype=float)
    # 确保协方差半正定
    sigma = np.maximum(sigma, sigma.T)
    sigma = sigma + 1e-8 * np.eye(n)
    w = cp.Variable(n)
    constraints = []
    if config.long_only:
        constraints.append(w >= config.min_weight or 0)
    if config.max_weight is not None:
        constraints.append(w <= config.max_weight)
    if config.sum_to_one:
        constraints.append(cp.sum(w) == 1)
    ret = mu @ w
    vol_sq = cp.quad_form(w, sigma)
    if config.objective == "min_vol":
        prob = cp.Problem(cp.Minimize(vol_sq), constraints)
    elif config.objective == "max_return":
        prob = cp.Problem(cp.Maximize(ret), constraints)
    elif config.objective == "mean_variance":
        prob = cp.Problem(
            cp.Maximize(ret - config.risk_aversion * vol_sq),
            constraints,
        )
    else:
        # max_sharpe: 等价于 max ret/sqrt(vol_sq)，用二次规划近似
        prob = cp.Problem(
            cp.Minimize(-ret + config.risk_aversion * vol_sq),
            constraints,
        )
    try:
        prob.solve(solver=cp.OSQP, verbose=False)
        if w.value is not None:
            return pd.Series(w.value, index=assets)
    except Exception:
        pass
    return pd.Series(1.0 / n, index=assets)


def rolling_weights(
    expected_returns_by_date: pd.DataFrame,
    cov_by_date: Optional[pd.DataFrame] = None,
    config: Optional[PortfolioOptimizationConfig] = None,
) -> pd.DataFrame:
    """
    批量优化：按日期迭代，返回每日权重 DataFrame（index=date, columns=assets）。
    expected_returns_by_date: index=date, columns=assets.
    cov_by_date: 若为单矩阵则所有日期共用；若为 MultiIndex (date, asset) 的协方差结构需另行实现。
    """
    config = config or PortfolioOptimizationConfig()
    dates = expected_returns_by_date.index
    assets = expected_returns_by_date.columns
    cov = cov_by_date if cov_by_date is not None else pd.DataFrame(
        np.eye(len(assets)) * 0.04,
        index=assets,
        columns=assets,
    )
    weights = []
    for d in dates:
        er = expected_returns_by_date.loc[d]
        w = optimize_weights(er, cov, config)
        weights.append(w)
    return pd.DataFrame(weights, index=dates)
