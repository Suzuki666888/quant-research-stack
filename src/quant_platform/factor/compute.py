"""
因子计算流水线
支持截面因子与单资产时序因子，输出 MultiIndex (date, asset) DataFrame。
因子可通过配置或 compute_factor(data) 接口注册。
"""
from typing import Any, Callable, Optional, Union

import pandas as pd
import numpy as np

# 因子注册表：name -> callable(data, **params) -> Series or DataFrame
_FACTOR_REGISTRY: dict[str, Callable[..., Union[pd.Series, pd.DataFrame]]] = {}


def register_factor(name: str, fn: Callable[..., Union[pd.Series, pd.DataFrame]]) -> None:
    _FACTOR_REGISTRY[name] = fn


def _momentum_20(data: pd.DataFrame, price_col: str = "close", window: int = 20) -> pd.Series:
    """20 日动量：过去 window 日收益率。"""
    if price_col not in data.columns:
        return pd.Series(dtype=float)
    p = data[price_col]
    return p.pct_change(window).reindex_like(p)


def _volatility_20(data: pd.DataFrame, price_col: str = "close", window: int = 20) -> pd.Series:
    """20 日波动率：过去 window 日收益率的滚动标准差。"""
    if price_col not in data.columns:
        return pd.Series(dtype=float)
    ret = data[price_col].pct_change()
    return ret.rolling(window).std().reindex_like(data[price_col])


def _ma_slope_20(data: pd.DataFrame, price_col: str = "close", window: int = 20) -> pd.Series:
    """20 日均线斜率（标准化）。"""
    if price_col not in data.columns:
        return pd.Series(dtype=float)
    ma = data[price_col].rolling(window).mean()
    slope = ma.diff()
    return slope.reindex_like(data[price_col])


# 注册内置因子
register_factor("momentum_20", lambda data, **kw: _momentum_20(data, **kw))
register_factor("volatility_20", lambda data, **kw: _volatility_20(data, **kw))
register_factor("ma_slope_20", lambda data, **kw: _ma_slope_20(data, **kw))


def compute_factor(
    data: pd.DataFrame,
    factor_name: str,
    params: Optional[dict[str, Any]] = None,
) -> pd.Series:
    """
    对单资产或多资产 data 计算因子。
    data 需含 date、asset（若多资产）及价格/量等列。
    返回与 data 同索引的 Series（因子值）。
    """
    params = params or {}
    if factor_name not in _FACTOR_REGISTRY:
        raise ValueError(f"Unknown factor: {factor_name}. Registered: {list(_FACTOR_REGISTRY)}")
    fn = _FACTOR_REGISTRY[factor_name]
    out = fn(data, **params)
    if isinstance(out, pd.DataFrame):
        out = out.iloc[:, 0]
    out = out.reindex(data.index) if hasattr(data, "index") else out
    return out


def compute_factor_cross_section(
    data: pd.DataFrame,
    factor_name: str,
    params: Optional[dict[str, Any]] = None,
) -> pd.DataFrame:
    """
    对全截面按 (date, asset) 计算因子，返回 MultiIndex (date, asset) 单列 DataFrame。
    data 应为研究层格式：索引 (date, asset)，列含 close 等。
    逐资产按时序计算因子再拼成截面。
    """
    if not isinstance(data.index, pd.MultiIndex) or data.index.names != ["date", "asset"] and data.index.names != ("date", "asset"):
        data = data.reset_index()
        if "date" in data.columns and "asset" in data.columns:
            data = data.set_index(["date", "asset"])
        else:
            return pd.DataFrame(columns=[factor_name])
    out_list = []
    for asset in data.index.get_level_values("asset").unique():
        ts = data.xs(asset, level="asset")
        if "close" not in ts.columns:
            continue
        ser = compute_factor(ts.reset_index(), factor_name, params)
        ser = ser.set_axis(ts.index)
        ser.index = pd.MultiIndex.from_arrays([ser.index, [asset] * len(ser)], names=["date", "asset"])
        out_list.append(ser)
    if not out_list:
        return pd.DataFrame(columns=[factor_name])
    return pd.concat(out_list).to_frame(factor_name)
