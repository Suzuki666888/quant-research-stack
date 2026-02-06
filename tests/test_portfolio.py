"""组合优化模块测试"""
import numpy as np
import pandas as pd
import pytest
pytest.importorskip("cvxpy")
from quant_platform.portfolio import optimize_weights, PortfolioOptimizationConfig


def test_optimize_weights_equal_weight_fallback():
    """无有效约束时应得到等权或可行解"""
    n = 5
    mu = pd.Series(np.random.randn(n) * 0.01, index=[f"A{i}" for i in range(n)])
    sigma = pd.DataFrame(np.eye(n) * 0.04, index=mu.index, columns=mu.index)
    w = optimize_weights(mu, sigma, PortfolioOptimizationConfig(long_only=True, sum_to_one=True))
    assert len(w) == n
    assert abs(w.sum() - 1.0) < 1e-5
    assert (w >= 0).all()


def test_optimize_weights_min_vol():
    config = PortfolioOptimizationConfig(objective="min_vol", long_only=True, sum_to_one=True)
    mu = pd.Series([0.01, 0.02, 0.015], index=["a", "b", "c"])
    sigma = pd.DataFrame([[0.04, 0, 0], [0, 0.09, 0], [0, 0, 0.06]], index=mu.index, columns=mu.index)
    w = optimize_weights(mu, sigma, config)
    assert len(w) == 3
    assert abs(w.sum() - 1.0) < 1e-5
