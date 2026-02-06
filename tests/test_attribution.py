"""归因模块测试"""
import numpy as np
import pandas as pd
import pytest
from quant_platform.attribution import risk_metrics, brinson_attribution, attribution_report_data


def test_risk_metrics():
    np.random.seed(1)
    ret = pd.Series(np.random.randn(100) * 0.01)
    m = risk_metrics(ret, periods_per_year=252)
    assert "annual_volatility" in m
    assert "sharpe_ratio" in m
    assert "max_drawdown" in m


def test_risk_metrics_with_benchmark():
    np.random.seed(1)
    ret = pd.Series(np.random.randn(100) * 0.01)
    bench = pd.Series(np.random.randn(100) * 0.008)
    m = risk_metrics(ret, benchmark_returns=bench, periods_per_year=252)
    assert "beta" in m
    assert "tracking_error" in m
    assert "information_ratio" in m


def test_brinson_attribution():
    dates = pd.date_range("2022-01-01", periods=5, freq="D")
    assets = ["X", "Y"]
    w_p = pd.DataFrame({a: 0.5 for a in assets}, index=dates)
    w_b = pd.DataFrame({a: 0.5 for a in assets}, index=dates)
    r_p = pd.DataFrame(np.random.randn(5, 2) * 0.01, index=dates, columns=assets)
    r_b = pd.DataFrame(np.random.randn(5, 2) * 0.008, index=dates, columns=assets)
    result = brinson_attribution(w_p, r_p, w_b, r_b)
    assert "allocation_effect" in result.columns
    assert "selection_effect" in result.columns
    assert len(result) == 5


def test_attribution_report_data():
    data = attribution_report_data(risk_metrics_dict={"sharpe_ratio": 0.5, "max_drawdown": -0.1})
    assert "risk_metrics" in data
    assert data["risk_metrics"]["sharpe_ratio"] == 0.5
