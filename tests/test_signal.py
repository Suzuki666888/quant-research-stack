"""信号模块测试"""
import numpy as np
import pandas as pd
import pytest
from quant_platform.signal import run_signal_pipeline, fuse_factors_linear, fuse_factors_rank_sum


@pytest.fixture
def factor_df():
    np.random.seed(42)
    dates = pd.date_range("2022-01-01", periods=20, freq="D")
    assets = ["A", "B", "C"]
    idx = pd.MultiIndex.from_product([dates, assets], names=["date", "asset"])
    return pd.DataFrame({
        "f1": np.random.randn(len(idx)),
        "f2": np.random.randn(len(idx)) * 0.5,
    }, index=idx)


def test_fuse_factors_linear(factor_df):
    w = fuse_factors_linear(factor_df, {"f1": 0.6, "f2": 0.4})
    assert len(w) == len(factor_df)
    assert not w.isna().all()


def test_fuse_factors_rank_sum(factor_df):
    w = fuse_factors_rank_sum(factor_df)
    assert len(w) == len(factor_df)
    assert w.min() >= 0 and w.max() <= 1


def test_run_signal_pipeline(factor_df):
    config = {
        "steps": {
            "preprocess": {"winsorize": True, "zscore": True},
            "fusion": {"method": "linear", "weights": {"f1": 0.5, "f2": 0.5}},
        }
    }
    out = run_signal_pipeline(factor_df, config)
    assert "signal" in out.columns
    assert len(out) == len(factor_df)
