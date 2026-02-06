"""
回测引擎：矩阵驱动日频
按日推进，目标权重 -> 调仓 -> 成本扣除 -> 更新净值。
"""
from dataclasses import dataclass, field
from typing import Any, Optional

import numpy as np
import pandas as pd

from quant_platform.cost import CostModel, Order, MarketData


@dataclass
class BacktestConfig:
    initial_capital: float = 1e6
    allow_short: bool = False
    cost_model: Optional[CostModel] = None
    rebalance_freq: str = "daily"
    benchmark: Optional[str] = None


@dataclass
class BacktestResult:
    nav: pd.Series
    daily_returns: pd.Series
    trades: pd.DataFrame
    positions: pd.DataFrame
    total_cost: float
    metrics: dict[str, float]


class BacktestEngine:
    """
    日频回测：给定每日目标权重、价格序列，模拟交易并产出净值与指标。
    """

    def __init__(self, config: Optional[BacktestConfig] = None) -> None:
        self.config = config or BacktestConfig()
        self.cost_model = self.config.cost_model or CostModel()

    def run(
        self,
        target_weights: pd.DataFrame,
        prices: pd.DataFrame,
        volumes: Optional[pd.DataFrame] = None,
        benchmark_returns: Optional[pd.Series] = None,
        experiment_id: Optional[str] = None,
        data_version: Optional[str] = None,
        code_commit: Optional[str] = None,
    ) -> BacktestResult:
        """
        target_weights: index=date, columns=assets, 每日目标权重（和为 1）。
        prices: index=date, columns=assets, 每日收盘价。
        benchmark_returns: 可选，与策略日收益对齐的基准日收益序列，用于计算 beta、跟踪误差、信息比率等。
        返回 BacktestResult（净值、收益、交易、持仓、总成本、汇总指标）。
        """
        dates = target_weights.index.intersection(prices.index).sort_values()
        if len(dates) == 0:
            return BacktestResult(
                nav=pd.Series(dtype=float),
                daily_returns=pd.Series(dtype=float),
                trades=pd.DataFrame(),
                positions=pd.DataFrame(),
                total_cost=0.0,
                metrics={},
            )
        assets = target_weights.columns.intersection(prices.columns).tolist()
        capital = self.config.initial_capital
        nav_list = [capital]
        date_list = [dates[0]]
        positions = {a: 0.0 for a in assets}
        total_cost = 0.0
        trade_rows = []

        for i in range(len(dates)):
            d = dates[i]
            target = target_weights.loc[d].reindex(assets).fillna(0)
            price = prices.loc[d].reindex(assets).fillna(np.nan)
            if i == 0:
                # 按目标权重建仓
                for a in assets:
                    if np.isnan(price.get(a, np.nan)) or price[a] <= 0:
                        continue
                    w = target.get(a, 0) or 0
                    if w <= 0:
                        continue
                    pos_value = capital * w
                    qty = pos_value / price[a]
                    order = Order(asset=a, side="buy", quantity=qty, price=price[a], notional=pos_value)
                    vol = volumes.loc[d].reindex([a]).fillna(0).iloc[0] if volumes is not None and d in volumes.index else None
                    md = MarketData(volume=vol, avg_daily_volume=vol) if vol else None
                    cost = self.cost_model.calculate(order, md)
                    total_cost += cost
                    positions[a] = qty
                port_value = sum(positions[a] * price.get(a, 0) for a in assets if not np.isnan(price.get(a, np.nan)))
                capital = port_value - total_cost
                nav_list.append(capital)
                date_list.append(d)
                continue

            # 持仓收益
            prev_d = dates[i - 1]
            prev_price = prices.loc[prev_d].reindex(assets)
            curr_price = price
            port_ret = 0.0
            for a in assets:
                if positions.get(a, 0) == 0:
                    continue
                p0, p1 = prev_price.get(a), curr_price.get(a)
                if pd.isna(p0) or pd.isna(p1) or p0 == 0:
                    continue
                port_ret += positions[a] * (p1 - p0)
            port_value_before = sum(positions[a] * prev_price.get(a, 0) for a in assets if not pd.isna(prev_price.get(a)))
            if port_value_before and port_value_before > 0:
                capital += port_ret

            # 调仓
            port_value = sum(positions[a] * curr_price.get(a, 0) for a in assets if not pd.isna(curr_price.get(a)))
            if port_value <= 0:
                port_value = capital
            rebalance_cost = 0.0
            for a in assets:
                if np.isnan(curr_price.get(a, np.nan)) or curr_price[a] <= 0:
                    continue
                target_w = target.get(a, 0) or 0
                current_value = positions.get(a, 0) * curr_price[a]
                target_value = port_value * target_w
                diff_value = target_value - current_value
                if abs(diff_value) < 1e-6:
                    continue
                qty_diff = diff_value / curr_price[a]
                side = "buy" if qty_diff > 0 else "sell"
                order = Order(asset=a, side=side, quantity=abs(qty_diff), price=curr_price[a], notional=abs(diff_value))
                vol = volumes.loc[d].reindex([a]).fillna(0).iloc[0] if volumes is not None and d in volumes.index else None
                md = MarketData(volume=vol, avg_daily_volume=vol) if vol else None
                cost = self.cost_model.calculate(order, md)
                total_cost += cost
                rebalance_cost += cost
                positions[a] = positions.get(a, 0) + qty_diff
                trade_rows.append({"date": d, "asset": a, "side": side, "quantity": abs(qty_diff), "cost": cost})

            capital = sum(positions[a] * curr_price.get(a, 0) for a in assets if not pd.isna(curr_price.get(a)))
            capital -= rebalance_cost
            nav_list.append(capital)
            date_list.append(d)

        nav_series = pd.Series(nav_list, index=date_list)
        nav_series = nav_series[~nav_series.index.duplicated(keep="last")]
        daily_ret = nav_series.pct_change().dropna()
        trades_df = pd.DataFrame(trade_rows) if trade_rows else pd.DataFrame(columns=["date", "asset", "side", "quantity", "cost"])
        positions_df = pd.DataFrame([{**{"date": d}, **{a: positions.get(a, 0) for a in assets}} for d in date_list]).set_index("date") if date_list else pd.DataFrame()

        # 汇总指标
        if len(nav_series) > 1:
            total_ret = (nav_series.iloc[-1] / nav_series.iloc[0]) - 1
            n_years = (nav_series.index[-1] - nav_series.index[0]).days / 365.25
            ann_ret = (1 + total_ret) ** (1 / n_years) - 1 if n_years > 0 else 0
            ann_vol = daily_ret.std() * np.sqrt(252) if len(daily_ret) > 1 else 0
            sharpe = ann_ret / ann_vol if ann_vol and ann_vol != 0 else 0
            cum = (1 + daily_ret).cumprod()
            run_max = cum.cummax()
            dd = (cum - run_max) / run_max
            mdd = float(dd.min()) if len(dd) else 0
        else:
            total_ret = ann_ret = ann_vol = sharpe = mdd = 0.0
        metrics = {
            "total_return": total_ret,
            "annual_return": ann_ret,
            "annual_volatility": ann_vol,
            "sharpe_ratio": sharpe,
            "max_drawdown": mdd,
            "total_cost": total_cost,
        }
        if benchmark_returns is not None and len(daily_ret) > 0:
            from quant_platform.attribution import risk_metrics as attr_risk_metrics
            bench_aligned = benchmark_returns.reindex(daily_ret.index).fillna(0)
            rel = attr_risk_metrics(daily_ret, benchmark_returns=bench_aligned, periods_per_year=252)
            metrics["beta"] = rel.get("beta", 0)
            metrics["tracking_error"] = rel.get("tracking_error", 0)
            metrics["information_ratio"] = rel.get("information_ratio", 0)
        if experiment_id:
            metrics["experiment_id"] = experiment_id
        if data_version:
            metrics["data_version"] = data_version
        if code_commit:
            metrics["code_commit"] = code_commit

        return BacktestResult(
            nav=nav_series,
            daily_returns=daily_ret,
            trades=trades_df,
            positions=positions_df,
            total_cost=total_cost,
            metrics=metrics,
        )
