"""
因子研究模块
因子计算流水线、评估（IC/IR/分组收益）、因子库存储。
"""
from .compute import compute_factor, compute_factor_cross_section, register_factor
from .evaluate import factor_ic_ir, factor_group_returns
from .library import save_factor_to_library, load_factor_from_library

__all__ = [
    "compute_factor",
    "compute_factor_cross_section",
    "register_factor",
    "factor_ic_ir",
    "factor_group_returns",
    "save_factor_to_library",
    "load_factor_from_library",
]
