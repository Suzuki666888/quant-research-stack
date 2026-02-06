"""
风险归因模块
业绩归因（Brinson）、风险归因（因子暴露与风险贡献）、风险指标、情景分析。
"""
from .performance import brinson_attribution
from .risk import factor_risk_attribution, risk_metrics
from .report_data import attribution_report_data

__all__ = [
    "brinson_attribution",
    "factor_risk_attribution",
    "risk_metrics",
    "attribution_report_data",
]
