"""
风险归因：因子暴露与风险贡献
风险指标：波动、回撤、IR、Beta、跟踪误差等。
"""
from typing import Optional, Tuple

import numpy as np
import pandas as pd


def factor_risk_attribution(
    weights: pd.Series,
    factor_exposure: pd.DataFrame,
    factor_cov: pd.DataFrame,
    idiosyncratic_var: Optional[pd.Series] = None,
) -> pd.DataFrame:
    """
    组合因子风险贡献。
    weights: index=assets, 组合权重
    factor_exposure: index=assets, columns=factors, 因子暴露
    factor_cov: factor 协方差矩阵
    返回：各因子对组合方差的贡献及特质风险（若有）。
    """
    assets = weights.index.intersection(factor_exposure.index).dropna()
    if len(assets) == 0:
        return pd.DataFrame()
    w = weights.reindex(assets).fillna(0).values.reshape(-1, 1)
    B = factor_exposure.reindex(index=assets).fillna(0).values
    f = B.T @ w
    factor_var = float((f.T @ factor_cov.values @ f))
    idio_var = 0.0
    if idiosyncratic_var is not None:
        idio = idiosyncratic_var.reindex(assets).fillna(0).values
        idio_var = float((w.T ** 2 * idio).sum())
    total_var = factor_var + idio_var
    contrib = []
    for i, fac in enumerate(factor_exposure.columns):
        ei = np.zeros((len(factor_cov), 1))
        ei[i] = 1
        marginal = (B @ factor_cov.values @ ei).T @ w
        contrib.append((fac, float(marginal * f[i])))
    result = pd.DataFrame(contrib, columns=["factor", "contribution"])
    result = result.set_index("factor")
    result.loc["idiosyncratic"] = idio_var
    result["contribution_pct"] = result["contribution"] / total_var if total_var else 0
    return result


def risk_metrics(
    returns: pd.Series,
    benchmark_returns: Optional[pd.Series] = None,
    periods_per_year: int = 252,
) -> dict:
    """
    年化波动、最大回撤、下行风险、夏普、IR、Beta、跟踪误差。
    """
    ret = returns.dropna()
    if ret.empty:
        return {}
    n = len(ret)
    ann_vol = ret.std() * np.sqrt(periods_per_year) if n > 1 else 0
    cum = (1 + ret).cumprod()
    run_max = cum.cummax()
    dd = (cum - run_max) / run_max
    mdd = float(dd.min()) if len(dd) else 0
    downside = ret[ret < 0]
    down_vol = downside.std() * np.sqrt(periods_per_year) if len(downside) > 1 else 0
    ann_ret = (cum.iloc[-1] ** (periods_per_year / n) - 1) if n and cum.iloc[-1] > 0 else 0
    sharpe = (ann_ret / ann_vol) if ann_vol and ann_vol != 0 else 0
    out = {
        "annual_volatility": ann_vol,
        "max_drawdown": mdd,
        "downside_volatility": down_vol,
        "annual_return": ann_ret,
        "sharpe_ratio": sharpe,
    }
    if benchmark_returns is not None:
        bench = benchmark_returns.reindex(ret.index).fillna(0)
        cov = ret.cov(bench)
        bench_var = bench.var()
        beta = cov / bench_var if bench_var and bench_var != 0 else 0
        te = (ret - bench).std() * np.sqrt(periods_per_year) if len(ret) > 1 else 0
        bench_clean = bench.dropna()
        n_bench = len(bench_clean)
        ann_ret_bench = (1 + bench_clean).prod() ** (periods_per_year / n_bench) - 1 if n_bench else 0
        active_ret = ann_ret - ann_ret_bench
        ir = (active_ret / te) if te and te != 0 else 0
        out["beta"] = float(beta)
        out["tracking_error"] = float(te)
        out["information_ratio"] = float(ir)
    return out
