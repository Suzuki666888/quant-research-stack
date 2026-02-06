"""
信号检验：对最终信号再算 IC、换手率等，确保 tradability。
"""
from typing import Optional

import pandas as pd
import numpy as np
from scipy import stats

from quant_platform.factor.evaluate import factor_ic, factor_turnover


def signal_ic(
    signal: pd.Series,
    forward_returns: pd.Series,
    method: str = "spearman",
) -> pd.Series:
    """信号与下期收益的截面 IC 序列。"""
    return factor_ic(signal, forward_returns, method=method)


def signal_turnover(
    signal: pd.Series,
    n_groups: int = 5,
) -> pd.Series:
    """信号分组换手率序列。"""
    return factor_turnover(signal, n_groups=n_groups)
