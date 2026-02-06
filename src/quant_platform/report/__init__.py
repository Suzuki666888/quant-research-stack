"""
可视化与报告模块
模板驱动报告、统一图表风格、净值/回撤/归因图、存档与对比。
"""
from .generator import generate_report
from .charts import plot_nav, plot_drawdown, plot_ic_series, plot_attribution_bars

__all__ = [
    "generate_report",
    "plot_nav",
    "plot_drawdown",
    "plot_ic_series",
    "plot_attribution_bars",
]
