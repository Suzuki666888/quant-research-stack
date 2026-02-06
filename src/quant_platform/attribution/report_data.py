"""
归因结果转为报告用结构化数据（JSON/dict）
"""
from typing import Any, Optional

import pandas as pd


def attribution_report_data(
    brinson_result: Optional[pd.DataFrame] = None,
    risk_attribution_result: Optional[pd.DataFrame] = None,
    risk_metrics_dict: Optional[dict] = None,
) -> dict[str, Any]:
    """将业绩归因、风险归因、风险指标转为报告模块可用的字典。"""
    out = {}
    if brinson_result is not None and not brinson_result.empty:
        out["brinson"] = {
            "allocation_effect_total": float(brinson_result["allocation_effect"].sum()),
            "selection_effect_total": float(brinson_result["selection_effect"].sum()),
            "interaction_total": float(brinson_result["interaction"].sum()),
            "table": brinson_result.to_dict(orient="index"),
        }
    if risk_attribution_result is not None and not risk_attribution_result.empty:
        out["risk_attribution"] = risk_attribution_result.to_dict(orient="index")
    if risk_metrics_dict:
        out["risk_metrics"] = risk_metrics_dict
    return out
