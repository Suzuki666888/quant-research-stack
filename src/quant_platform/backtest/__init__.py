"""
回测引擎模块
日频历史模拟、组合更新、成本集成、统一结果格式与指标。
"""
from .engine import BacktestEngine, BacktestConfig, BacktestResult
from .export import export_result

__all__ = ["BacktestEngine", "BacktestConfig", "BacktestResult", "export_result"]
