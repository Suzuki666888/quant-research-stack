"""
交易成本模型：佣金、滑点、冲击
统一接口 calc_cost(order, market_data) -> cost；支持简化/精细模式。
"""
from dataclasses import dataclass, field
from typing import Any, Optional

import numpy as np


@dataclass
class Order:
    """订单信息，供成本模块计算。"""
    asset: str
    side: str  # "buy" | "sell"
    quantity: float
    price: float
    notional: Optional[float] = None  # 成交金额，若已知
    market: str = "crypto"  # crypto | stock_cn | stock_us | ...


@dataclass
class MarketData:
    """市场状态：成交量等，用于冲击估算。"""
    volume: Optional[float] = None  # 当日或近期成交量
    avg_daily_volume: Optional[float] = None
    bid_ask_spread_bps: Optional[float] = None
    volatility: Optional[float] = None


class CostModel:
    """
    分层成本：佣金税费 + 价差滑点 + 冲击。
    参数化设计，参数可从配置或 DB 加载；支持简化/精细模式。
    """

    def __init__(
        self,
        commission_rate: float = 0.001,
        slippage_bps: float = 5.0,
        impact_coef: float = 0.1,
        use_impact: bool = False,
        market_params: Optional[dict[str, dict]] = None,
    ) -> None:
        self.commission_rate = commission_rate
        self.slippage_bps = slippage_bps
        self.impact_coef = impact_coef
        self.use_impact = use_impact
        self.market_params = market_params or {}

    def _params_for_market(self, market: str) -> dict:
        p = {
            "commission_rate": self.commission_rate,
            "slippage_bps": self.slippage_bps,
            "impact_coef": self.impact_coef,
        }
        p.update(self.market_params.get(market, {}))
        return p

    def calc_commission(self, order: Order) -> float:
        notional = order.notional if order.notional is not None else order.quantity * order.price
        rate = self._params_for_market(order.market).get("commission_rate", self.commission_rate)
        return abs(notional) * rate

    def calc_slippage(self, order: Order, market_data: Optional[MarketData] = None) -> float:
        notional = order.notional if order.notional is not None else order.quantity * order.price
        bps = self.slippage_bps
        if market_data and market_data.bid_ask_spread_bps is not None:
            bps = market_data.bid_ask_spread_bps
        bps = self._params_for_market(order.market).get("slippage_bps", bps)
        return abs(notional) * (bps / 10000.0)

    def calc_impact(self, order: Order, market_data: Optional[MarketData] = None) -> float:
        if not self.use_impact or not market_data or market_data.avg_daily_volume is None or market_data.avg_daily_volume <= 0:
            return 0.0
        # 简化冲击：与 (quantity / avg_daily_volume) 成比例
        participation = abs(order.quantity) / market_data.avg_daily_volume
        coef = self._params_for_market(order.market).get("impact_coef", self.impact_coef)
        notional = order.notional if order.notional is not None else order.quantity * order.price
        return abs(notional) * coef * (participation ** 0.5)

    def calculate(
        self,
        order: Order,
        market_data: Optional[MarketData] = None,
    ) -> float:
        """
        计算该笔订单的总成本（金额）。
        回测引擎在每笔模拟成交时调用。
        """
        commission = self.calc_commission(order)
        slippage = self.calc_slippage(order, market_data)
        impact = self.calc_impact(order, market_data)
        return commission + slippage + impact
