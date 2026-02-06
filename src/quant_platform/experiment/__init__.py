"""
一键实验：数据 → 因子 → 信号 → 组合 → 回测 → 归因 → 报告
"""
from .runner import run_experiment
from .config_loader import load_experiment_config, run_experiment_from_config
from .compare import compare_experiments

__all__ = ["run_experiment", "load_experiment_config", "run_experiment_from_config", "compare_experiments"]
