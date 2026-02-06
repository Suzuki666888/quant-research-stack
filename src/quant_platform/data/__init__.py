"""
数据与流水线模块
- 统一 Data API: load_data(asset, fields, date_range)
- 分层存储: Raw -> Processed -> Research
- 数据源适配器与元数据管理
"""
from .api import load_data
from .metadata import get_metadata_store

__all__ = ["load_data", "get_metadata_store"]
