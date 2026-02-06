"""回测导出与基准测试"""
import tempfile
from pathlib import Path
import pandas as pd
import numpy as np
import pytest
from quant_platform.backtest import BacktestEngine, BacktestConfig, BacktestResult, export_result
from quant_platform.cost import CostModel


@pytest.fixture
def small_result():
    dates = pd.date_range("2022-01-01", periods=5, freq="D")
    nav = pd.Series([100.0, 101.0, 100.5, 102.0, 101.5], index=dates)
    ret = nav.pct_change().dropna()
    return BacktestResult(
        nav=nav,
        daily_returns=ret,
        trades=pd.DataFrame([{"date": dates[1], "asset": "A", "cost": 0.1}]),
        positions=pd.DataFrame(),
        total_cost=0.1,
        metrics={"total_return": 0.015, "sharpe_ratio": 0.2},
    )


def test_export_result(small_result):
    with tempfile.TemporaryDirectory() as d:
        paths = export_result(small_result, d)
        assert "nav" in paths
        assert Path(paths["nav"]).exists()
        assert "metrics" in paths
        assert Path(paths["metrics"]).exists()
        content = Path(paths["metrics"]).read_text(encoding="utf-8")
        assert "sharpe_ratio" in content


def test_backtest_with_benchmark():
    np.random.seed(42)
    dates = pd.date_range("2022-01-01", periods=30, freq="D")
    assets = ["X", "Y"]
    prices = pd.DataFrame(
        100 * (1 + np.random.randn(30 * 2).reshape(30, 2).cumsum(axis=0) * 0.01),
        index=dates,
        columns=assets,
    )
    weights = pd.DataFrame({a: 0.5 for a in assets}, index=dates)
    benchmark_returns = pd.Series(np.random.randn(30) * 0.005, index=dates)
    engine = BacktestEngine(BacktestConfig(cost_model=CostModel(commission_rate=0)))
    result = engine.run(weights, prices, benchmark_returns=benchmark_returns)
    assert "beta" in result.metrics
    assert "tracking_error" in result.metrics
    assert "information_ratio" in result.metrics
