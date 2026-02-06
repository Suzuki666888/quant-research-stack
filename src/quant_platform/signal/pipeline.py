"""
信号流水线：预处理 -> 融合 -> 统一信号格式
配置驱动（YAML/JSON），可插拔各步实现。
"""
from pathlib import Path
from typing import Any, Optional, Union

import pandas as pd
import numpy as np
import yaml
import json

from .fusion import fuse_factors_linear, fuse_factors_rank_sum


def load_signal_config(path: Union[str, Path]) -> dict[str, Any]:
    path = Path(path)
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    if path.suffix in (".yaml", ".yml"):
        return yaml.safe_load(text) or {}
    if path.suffix == ".json":
        return json.loads(text)
    return {}


def _winsorize(ser: pd.Series, lower: float = 0.01, upper: float = 0.99) -> pd.Series:
    q = ser.quantile([lower, upper])
    return ser.clip(q.iloc[0], q.iloc[1])


def _standardize(ser: pd.Series) -> pd.Series:
    return (ser - ser.mean()) / ser.std() if ser.std() and ser.std() != 0 else ser - ser.mean()


def run_signal_pipeline(
    factor_df: pd.DataFrame,
    config: dict[str, Any],
    scheme_id: Optional[str] = None,
) -> pd.DataFrame:
    """
    执行信号流水线：预处理（去极值、标准化）-> 融合 -> 输出。
    factor_df: MultiIndex (date, asset)，列为因子名。
    config: steps.preprocess (winsorize, zscore), steps.fusion (method, weights)。
    返回同结构的 DataFrame，列为 signal（或多列由配置定）。
    """
    config = config or {}
    steps = config.get("steps", {})
    preprocess = steps.get("preprocess", {})
    fusion = steps.get("fusion", {})

    out = factor_df.copy()
    if not isinstance(out.index, pd.MultiIndex):
        out = out.reset_index().set_index(["date", "asset"]) if "date" in out.columns and "asset" in out.columns else out

    # 预处理：按截面去极值、标准化
    for col in out.columns:
        if preprocess.get("winsorize"):
            lower = preprocess.get("winsorize_lower", 0.01)
            upper = preprocess.get("winsorize_upper", 0.99)
            for dt, g in out[col].groupby(level="date"):
                out.loc[g.index, col] = _winsorize(g, lower, upper).values
        if preprocess.get("zscore"):
            for dt, g in out[col].groupby(level="date"):
                out.loc[g.index, col] = _standardize(g).values

    # 融合
    method = fusion.get("method", "linear")
    weights = fusion.get("weights")  # list 或 dict 因子名 -> 权重
    if method == "linear" and weights:
        if isinstance(weights, list):
            weights = {c: w for c, w in zip(out.columns, weights)}
        signal_ser = fuse_factors_linear(out, weights)
    elif method == "rank_sum":
        signal_ser = fuse_factors_rank_sum(out)
    else:
        signal_ser = fuse_factors_linear(out, {c: 1.0 / len(out.columns) for c in out.columns})
    out = out.assign(signal=signal_ser)
    return out[["signal"]].copy()
