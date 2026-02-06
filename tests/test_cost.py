"""交易成本模块测试"""
import pytest
from quant_platform.cost import CostModel, Order, MarketData, load_cost_config


def test_cost_model_commission():
    m = CostModel(commission_rate=0.001)
    o = Order(asset="BTC", side="buy", quantity=1.0, price=50000.0, notional=50000.0)
    c = m.calc_commission(o)
    assert c == 50.0


def test_cost_model_slippage():
    m = CostModel(slippage_bps=10.0)
    o = Order(asset="BTC", side="buy", quantity=1.0, price=50000.0, notional=50000.0)
    s = m.calc_slippage(o)
    assert abs(s - 50000.0 * 10 / 10000) < 1e-6


def test_cost_model_calculate():
    m = CostModel(commission_rate=0.001, slippage_bps=5.0, use_impact=False)
    o = Order(asset="BTC", side="buy", quantity=1.0, price=50000.0, notional=50000.0)
    total = m.calculate(o)
    assert total >= 50.0  # commission at least
    assert total < 100.0  # commission + slippage reasonable


def test_load_cost_config_none():
    m = load_cost_config(None)
    assert isinstance(m, CostModel)
    assert m.commission_rate == 0.001
