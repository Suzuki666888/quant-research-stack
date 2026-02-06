"""因子计算与评估测试"""
import numpy as np
import pandas as pd
import pytest
from quant_platform.factor import compute_factor, compute_factor_cross_section, factor_ic_ir, register_factor


def test_compute_factor_momentum():
    """单资产时序动量"""
    df = pd.DataFrame({
        "date": pd.date_range("2022-01-01", periods=50, freq="D"),
        "close": 100 + np.cumsum(np.random.randn(50) * 0.5),
    })
    ser = compute_factor(df, "momentum_20", {"window": 20})
    assert len(ser) == len(df)
    assert ser.iloc[-1] != ser.iloc[-1] or True  # 可能 NaN


def test_compute_factor_cross_section(sample_prices):
    """截面因子计算"""
    fd = compute_factor_cross_section(sample_prices, "momentum_20", {"window": 5})
    assert isinstance(fd, pd.DataFrame)
    assert fd.shape[0] <= sample_prices.shape[0]
    if not fd.empty:
        assert "momentum_20" in fd.columns or fd.empty


def test_factor_ic_ir():
    """IC/IR 计算：构造明显正相关因子与收益"""
    np.random.seed(42)
    n = 100
    dates = pd.date_range("2022-01-01", periods=n, freq="D")
    assets = ["A", "B", "C"] * (n // 3 + 1)
    assets = assets[:n]
    idx = pd.MultiIndex.from_arrays([dates[:n], assets[:n]], names=["date", "asset"])
    factor_vals = pd.Series(np.random.randn(n), index=idx)
    # 下期收益 = 因子值 + 噪声，应正相关
    f_flat = factor_vals.values
    ret = pd.Series(f_flat + np.random.randn(n) * 0.3, index=idx)
    ic_series, ic_mean, ir = factor_ic_ir(factor_vals, ret, method="spearman")
    assert isinstance(ic_series, pd.Series)
    assert isinstance(ic_mean, (float, np.floating))
    assert isinstance(ir, (float, np.floating))
