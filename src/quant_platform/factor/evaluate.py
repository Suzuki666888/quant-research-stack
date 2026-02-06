"""
因子绩效评估
IC（Spearman）、IR、分组收益、多空收益；可与 Alphalens 结合使用。
"""
from typing import Optional, Tuple

import numpy as np
import pandas as pd
from scipy import stats


def factor_ic(
    factor_values: pd.Series,
    forward_returns: pd.Series,
    method: str = "spearman",
) -> pd.Series:
    """
    按日计算因子与下期收益的相关系数（IC）。
    factor_values 与 forward_returns 应对齐 (date, asset)；forward_returns 为下一期收益。
    """
    aligned = factor_values.align(forward_returns, join="inner")
    f, r = aligned[0], aligned[1]
    if f.empty or r.empty:
        return pd.Series(dtype=float)
    by_date = []
    for dt, g in f.groupby(level="date"):
        if dt not in r.index.get_level_values("date"):
            continue
        rr = r.xs(dt, level="date").reindex(g.index.get_level_values("asset"))
        rr = rr.dropna()
        gg = g.droplevel("date").reindex(rr.index).dropna()
        common = gg.index.intersection(rr.index)
        if len(common) < 5:
            continue
        if method == "spearman":
            ic, _ = stats.spearmanr(gg.loc[common], rr.loc[common])
        else:
            ic, _ = stats.pearsonr(gg.loc[common], rr.loc[common])
        by_date.append((dt, ic if not np.isnan(ic) else np.nan))
    return pd.Series(dict(by_date)).sort_index()


def factor_ic_ir(
    factor_values: pd.Series,
    forward_returns: pd.Series,
    method: str = "spearman",
) -> Tuple[pd.Series, float, float]:
    """
    返回 (IC 序列, IC 均值, IR = IC_mean / IC_std)。
    """
    ic_series = factor_ic(factor_values, forward_returns, method=method)
    ic_mean = float(ic_series.mean())
    ic_std = float(ic_series.std())
    ir = ic_mean / ic_std if ic_std and not np.isnan(ic_std) else np.nan
    return ic_series, ic_mean, ir


def factor_group_returns(
    factor_values: pd.Series,
    forward_returns: pd.Series,
    n_groups: int = 5,
) -> pd.DataFrame:
    """
    按因子值分组，计算各组平均下期收益（多空为组1 - 组n_groups）。
    返回 DataFrame: index=date, columns=group_1, ..., group_N, long_short。
    """
    aligned = factor_values.align(forward_returns, join="inner")
    f, r = aligned[0], aligned[1]
    if f.empty or r.empty:
        return pd.DataFrame()
    by_date = []
    for dt, g in f.groupby(level="date"):
        rr = r.xs(dt, level="date", drop_level=False).reindex(g.index.get_level_values("asset"))
        gg = g.droplevel("date")
        common = gg.dropna().index.intersection(rr.dropna().index)
        if len(common) < n_groups:
            continue
        q = pd.qcut(gg.loc[common], n_groups, labels=False, duplicates="drop") + 1
        grp_ret = rr.loc[common].groupby(q).mean()
        grp_ret = grp_ret.to_dict()
        if len(grp_ret) >= 2:
            grp_ret["long_short"] = grp_ret.get(1, 0) - grp_ret.get(n_groups, 0)
        by_date.append((dt, grp_ret))
    if not by_date:
        return pd.DataFrame()
    return pd.DataFrame(dict(by_date)).T


def factor_turnover(factor_values: pd.Series, n_groups: int = 5) -> pd.Series:
    """按日计算因子分组换手率（上期组内本期仍在该组的比例的反面）。"""
    f = factor_values.dropna()
    if f.empty or not isinstance(f.index, pd.MultiIndex):
        return pd.Series(dtype=float)
    dates = f.index.get_level_values("date").unique().sort_values()
    turnover = []
    for i in range(1, len(dates)):
        prev_dt, curr_dt = dates[i - 1], dates[i]
        prev = f.xs(prev_dt, level="date")
        curr = f.xs(curr_dt, level="date")
        common = prev.index.intersection(curr.index)
        if len(common) < n_groups:
            continue
        prev_q = pd.qcut(prev.reindex(common).dropna(), n_groups, labels=False, duplicates="drop")
        curr_q = pd.qcut(curr.reindex(common).dropna(), n_groups, labels=False, duplicates="drop")
        same = (prev_q == curr_q).sum()
        turnover.append((curr_dt, 1.0 - same / len(common)))
    return pd.Series(dict(turnover)).sort_index()
