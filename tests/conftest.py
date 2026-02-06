"""Pytest fixtures: 共享的测试数据与路径"""
import os
from pathlib import Path

import pandas as pd
import pytest

# 测试时使用临时数据根，避免污染项目 data/
@pytest.fixture(scope="session")
def test_data_root(tmp_path_factory):
    root = tmp_path_factory.mktemp("quant_data")
    os.environ["QUANT_DATA_ROOT"] = str(root)
    return root


@pytest.fixture
def sample_prices():
    """日频价格 DataFrame，index=(date, asset), columns=close, volume"""
    dates = pd.date_range("2022-01-01", periods=30, freq="D")
    assets = ["A", "B"]
    idx = pd.MultiIndex.from_product([dates, assets], names=["date", "asset"])
    import numpy as np
    np.random.seed(42)
    close = 100 * (1 + np.random.randn(len(idx)).cumsum() * 0.01)
    close = np.maximum(close, 1)
    return pd.DataFrame({"close": close, "volume": np.abs(np.random.randn(len(idx)) * 1000)}, index=idx)


@pytest.fixture
def sample_weights_df(sample_prices):
    """每日等权权重 DataFrame"""
    dates = sample_prices.index.get_level_values("date").unique()
    assets = sample_prices.index.get_level_values("asset").unique()
    return pd.DataFrame(
        {a: 1.0 / len(assets) for a in assets},
        index=dates,
    )
