#!/usr/bin/env python3
"""一键运行端到端实验：数据 -> 因子 -> 信号 -> 回测 -> 归因 -> 报告"""
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))

if __name__ == "__main__":
    from quant_platform.experiment import run_experiment

    config_dir = root / "config"
    result = run_experiment(
        date_range=("2022-06-01", "2024-06-01"),
        assets=["BTCUSDT", "ETHUSDT", "AAPL"],
        signal_config_path=config_dir / "signal_example.yaml",
        cost_config_path=config_dir / "cost_default.yaml",
        report_dir=root / "reports",
    )
    print("Experiment result:", result)
