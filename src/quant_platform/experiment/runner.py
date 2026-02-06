"""
端到端实验执行器
按配置执行：加载数据 -> 因子计算 -> 信号 -> 目标权重 -> 回测 -> 归因 -> 报告，并记录实验元数据。
"""
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Union

import numpy as np
import pandas as pd

from quant_platform.data import load_data, get_metadata_store
from quant_platform.factor import compute_factor_cross_section
from quant_platform.signal import run_signal_pipeline, load_signal_config
from quant_platform.cost import CostModel
from quant_platform.cost.config_loader import load_cost_config
from quant_platform.backtest import BacktestEngine, BacktestConfig
from quant_platform.attribution import risk_metrics, attribution_report_data
from quant_platform.report import generate_report


def _signal_to_weights(signal_df: pd.DataFrame, long_only: bool = True) -> pd.DataFrame:
    """将信号 DataFrame (date, asset) -> signal 转为每日权重（非负、和为 1）。"""
    signal_ser = signal_df["signal"] if "signal" in signal_df.columns else signal_df.iloc[:, 0]
    out = []
    for dt, g in signal_ser.groupby(level="date"):
        s = g.droplevel("date")
        if long_only:
            s = s.clip(lower=0)
        if s.sum() == 0 or pd.isna(s.sum()):
            w = pd.Series(1.0 / len(s), index=s.index)
        else:
            w = s / s.sum()
        w.name = dt
        out.append(w)
    return pd.DataFrame(out)


def run_experiment(
    experiment_id: Optional[str] = None,
    date_range: tuple[str, str] = ("2022-01-01", "2024-12-31"),
    assets: Optional[list[str]] = None,
    pipeline_config_path: Optional[Path] = None,
    signal_config_path: Optional[Path] = None,
    cost_config_path: Optional[Path] = None,
    report_dir: Optional[Path] = None,
    data_version: Optional[str] = None,
) -> dict[str, Any]:
    """
    一键运行完整研究流程：
    1. 加载行情数据
    2. 计算因子（momentum_20, volatility_20, ma_slope_20）并合并
    3. 运行信号流水线（需 signal_config_path 或使用默认融合）
    4. 信号转目标权重
    5. 回测（含成本）
    6. 风险指标与归因摘要
    7. 生成 HTML 报告并写入 report_dir
    8. 记录实验到元数据
    """
    assets = assets or ["BTCUSDT", "ETHUSDT", "AAPL"]
    experiment_id = experiment_id or f"exp_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
    report_dir = Path(report_dir) if report_dir else Path(__file__).resolve().parents[3] / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    # 1. 数据
    df = load_data(assets, ["open", "high", "low", "close", "volume"], date_range, layer="research", version=data_version)
    if df.empty:
        df = load_data(assets, ["open", "high", "low", "close", "volume"], date_range)
    if df.empty or "close" not in df.columns:
        return {"error": "No data loaded", "experiment_id": experiment_id}

    # 2. 因子
    factor_dfs = []
    for name in ["momentum_20", "volatility_20", "ma_slope_20"]:
        try:
            fd = compute_factor_cross_section(df, name, {})
            if not fd.empty:
                factor_dfs.append(fd)
        except Exception:
            continue
    if not factor_dfs:
        return {"error": "No factors computed", "experiment_id": experiment_id}
    factor_df = pd.concat(factor_dfs, axis=1, join="inner").dropna(how="all")

    # 3. 信号
    signal_config = load_signal_config(signal_config_path) if signal_config_path else {}
    if not signal_config.get("steps"):
        signal_config = {
            "steps": {
                "preprocess": {"winsorize": True, "zscore": True},
                "fusion": {"method": "linear", "weights": {c: 1.0 / len(factor_df.columns) for c in factor_df.columns}},
            }
        }
    signal_df = run_signal_pipeline(factor_df, signal_config)

    # 4. 权重
    target_weights = _signal_to_weights(signal_df, long_only=True)
    prices = df["close"].unstack(level="asset")
    target_weights = target_weights.reindex(columns=prices.columns).fillna(0)
    volumes = df["volume"].unstack(level="asset") if "volume" in df.columns else None
    common_dates = target_weights.index.intersection(prices.index).sort_values()
    target_weights = target_weights.loc[common_dates].fillna(0)
    prices = prices.loc[common_dates].ffill().dropna(how="all")
    if prices.empty:
        return {"error": "No prices after align", "experiment_id": experiment_id}
    target_weights = target_weights.reindex(prices.index).fillna(0)
    target_weights = target_weights.reindex(columns=prices.columns).fillna(0)
    prices = prices.reindex(columns=target_weights.columns).ffill()
    if target_weights.empty or prices.empty:
        return {"error": "No common dates after align", "experiment_id": experiment_id}

    # 5. 成本与回测
    cost_model = load_cost_config(cost_config_path) if cost_config_path else CostModel()
    engine = BacktestEngine(BacktestConfig(cost_model=cost_model))
    result = engine.run(target_weights, prices, volumes, experiment_id=experiment_id, data_version=data_version)

    # 6. 归因
    risk_met = risk_metrics(result.daily_returns, periods_per_year=252)
    attribution = attribution_report_data(risk_metrics_dict=risk_met)
    attribution["risk_metrics"] = risk_met

    # 7. 报告
    report_path = report_dir / f"{experiment_id}.html"
    generate_report(
        report_path,
        nav=result.nav,
        metrics=result.metrics,
        attribution=attribution,
        experiment_id=experiment_id,
        data_version=data_version,
        title=f"策略回测报告 - {experiment_id}",
        charts_dir=report_dir / "charts" / experiment_id,
    )

    # 8. 元数据（含汇总指标便于对比）
    get_metadata_store().record_experiment(
        experiment_id,
        data_version=data_version,
        config_snapshot={
            "date_range": list(date_range),
            "assets": assets,
            "signal_config_path": str(signal_config_path) if signal_config_path else None,
            "cost_config_path": str(cost_config_path) if cost_config_path else None,
        },
        summary_metrics=result.metrics,
    )

    return {
        "experiment_id": experiment_id,
        "metrics": result.metrics,
        "report_path": str(report_path),
        "attribution": attribution,
    }
