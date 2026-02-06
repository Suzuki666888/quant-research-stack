"""
多因子融合：线性加权、打分排序等
"""
from typing import Optional

import pandas as pd
import numpy as np


def fuse_factors_linear(
    factor_df: pd.DataFrame,
    weights: Optional[dict[str, float]] = None,
) -> pd.Series:
    """
    线性加权融合多因子。factor_df 列为因子名，weights 为因子名 -> 权重。
    缺失权重按等权。
    """
    if factor_df.empty:
        return pd.Series(dtype=float)
    w = weights or {c: 1.0 / len(factor_df.columns) for c in factor_df.columns}
    total_w = sum(w.get(c, 0) for c in factor_df.columns)
    if total_w == 0:
        total_w = 1.0
    out = pd.Series(0.0, index=factor_df.index)
    for c in factor_df.columns:
        out = out + (w.get(c, 0) / total_w) * factor_df[c].fillna(0)
    return out


def fuse_factors_rank_sum(
    factor_df: pd.DataFrame,
    ascending: Optional[dict[str, bool]] = None,
) -> pd.Series:
    """
    按日截面排名后加总（每个因子先排名再等权加和）。
    ascending: 因子名 -> True 表示越小越好（如波动率）。
    """
    if factor_df.empty:
        return pd.Series(dtype=float)
    ascending = ascending or {}
    out = pd.Series(0.0, index=factor_df.index)
    for dt, g in factor_df.groupby(level="date"):
        r = pd.DataFrame(index=g.index)
        for c in g.columns:
            r[c] = g[c].rank(ascending=ascending.get(c, False), pct=True)
        out.loc[g.index] = r.mean(axis=1).values
    return out
