"""
从 YAML/JSON 加载 CostModel 配置
"""
from pathlib import Path
from typing import Any, Optional, Union

import yaml

from .model import CostModel


def load_cost_config(path: Optional[Union[str, Path]] = None) -> CostModel:
    """
    从配置文件加载成本参数并返回 CostModel。
    若 path 为空则返回默认 CostModel。
    """
    if not path:
        return CostModel()
    path = Path(path)
    if not path.exists():
        return CostModel()
    text = path.read_text(encoding="utf-8")
    data = yaml.safe_load(text) or {}
    return CostModel(
        commission_rate=float(data.get("commission_rate", 0.001)),
        slippage_bps=float(data.get("slippage_bps", 5.0)),
        impact_coef=float(data.get("impact_coef", 0.1)),
        use_impact=bool(data.get("use_impact", False)),
        market_params=data.get("market_params") or {},
    )
