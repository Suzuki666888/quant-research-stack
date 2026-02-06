"""
业绩归因：Brinson 方法
将超额收益分解为配置效应与选股效应。
"""
from typing import Optional

import pandas as pd
import numpy as np


def brinson_attribution(
    portfolio_weights: pd.DataFrame,
    portfolio_returns: pd.DataFrame,
    benchmark_weights: pd.DataFrame,
    benchmark_returns: pd.DataFrame,
    group_col: Optional[str] = None,
) -> pd.DataFrame:
    """
    简化的 Brinson 归因：按日或按组分解。
    portfolio_weights: index=date, columns=assets (或 groups)
    portfolio_returns / benchmark_returns: 同结构，各资产/组收益
    若 group_col 为 None，则按资产直接算配置效应与选股效应。
    返回 DataFrame：各日期（或各组）的 allocation_effect, selection_effect, interaction。
    """
    dates = portfolio_weights.index.intersection(portfolio_returns.index).intersection(
        benchmark_weights.index
    ).intersection(benchmark_returns.index).sort_values()
    if len(dates) == 0:
        return pd.DataFrame(columns=["allocation_effect", "selection_effect", "interaction"])
    assets = portfolio_weights.columns.intersection(portfolio_returns.columns).intersection(
        benchmark_weights.columns
    ).intersection(benchmark_returns.columns)
    allocation_effect = []
    selection_effect = []
    interaction = []
    for d in dates:
        w_p = portfolio_weights.loc[d].reindex(assets).fillna(0)
        w_b = benchmark_weights.loc[d].reindex(assets).fillna(0)
        r_p = portfolio_returns.loc[d].reindex(assets).fillna(0)
        r_b = benchmark_returns.loc[d].reindex(assets).fillna(0)
        R_b = (w_b * r_b).sum()
        allocation = ((w_p - w_b) * r_b).sum()
        selection = (w_b * (r_p - r_b)).sum()
        inter = ((w_p - w_b) * (r_p - r_b)).sum()
        allocation_effect.append(allocation)
        selection_effect.append(selection)
        interaction.append(inter)
    return pd.DataFrame(
        {
            "allocation_effect": allocation_effect,
            "selection_effect": selection_effect,
            "interaction": interaction,
        },
        index=dates,
    )
