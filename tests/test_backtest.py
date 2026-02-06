"""回测引擎测试：使用合成数据"""
import numpy as np
import pandas as pd
import pytest
from quant_platform.backtest import BacktestEngine, BacktestConfig, BacktestResult
from quant_platform.cost import CostModel


@pytest.fixture
def synthetic_prices():
    dates = pd.date_range("2022-01-01", periods=20, freq="D")
    assets = ["X", "Y"]
    np.random.seed(1)
    p = 100 * (1 + np.random.randn(len(dates) * len(assets)).reshape(len(dates), len(assets)).cumsum(axis=0) * 0.01)
    p = np.maximum(p, 1)
    return pd.DataFrame(p, index=dates, columns=assets)


@pytest.fixture
def equal_weights(synthetic_prices):
    n = synthetic_prices.shape[1]
    return pd.DataFrame(
        {c: 1.0 / n for c in synthetic_prices.columns},
        index=synthetic_prices.index,
    )


def test_backtest_engine_basic(synthetic_prices, equal_weights):
    engine = BacktestEngine(BacktestConfig(cost_model=CostModel(commission_rate=0)))
    result = engine.run(equal_weights, synthetic_prices)
    assert isinstance(result, BacktestResult)
    assert len(result.nav) > 0
    assert "total_return" in result.metrics
    assert "sharpe_ratio" in result.metrics
    assert result.total_cost >= 0


def test_backtest_engine_with_cost(synthetic_prices, equal_weights):
    engine = BacktestEngine(BacktestConfig(cost_model=CostModel(commission_rate=0.001)))
    result = engine.run(equal_weights, synthetic_prices)
    assert result.total_cost >= 0
    assert result.metrics["total_return"] is not None
