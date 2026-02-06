"""
数据源抽象接口
所有数据源适配器实现此接口，便于扩展新数据源。
"""
from abc import ABC, abstractmethod
from typing import Any, Optional

import pandas as pd


class DataSource(ABC):
    """数据源抽象基类。新增数据源只需实现 fetch 并注册即可。"""

    name: str = "base"

    @abstractmethod
    def fetch(
        self,
        asset: str,
        fields: list[str],
        date_range: tuple[str, str],
        **kwargs: Any,
    ) -> pd.DataFrame:
        """
        从该数据源拉取指定资产、字段、区间的原始数据。
        返回 DataFrame，建议包含 date 列及 fields 对应列。
        """
        pass

    @abstractmethod
    def list_assets(self) -> list[str]:
        """返回该数据源支持的资产/标的列表（如交易对、股票代码）。"""
        pass

    def supports(self, asset: str) -> bool:
        """是否支持该资产。默认用 list_assets() 判断。"""
        return asset in self.list_assets()
