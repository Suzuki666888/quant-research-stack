"""
组合优化模块
将信号/预期收益转化为权重；支持目标与约束分离、风险模型接口、单期/批量。
"""
from .optimizer import optimize_weights, PortfolioOptimizationConfig

__all__ = ["optimize_weights", "PortfolioOptimizationConfig"]
