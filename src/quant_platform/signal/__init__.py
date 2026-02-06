"""
信号分析模块
信号流水线（预处理 -> 融合 -> 输出）、多因子融合、信号检验与方案管理。
"""
from .pipeline import run_signal_pipeline, load_signal_config
from .fusion import fuse_factors_linear, fuse_factors_rank_sum
from .validate import signal_ic, signal_turnover

__all__ = [
    "run_signal_pipeline",
    "load_signal_config",
    "fuse_factors_linear",
    "fuse_factors_rank_sum",
    "signal_ic",
    "signal_turnover",
]
