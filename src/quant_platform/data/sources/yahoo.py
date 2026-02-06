"""
股票数据源适配器（Yahoo Finance 风格）
使用 Yahoo Finance 公开 CSV 接口获取日频 OHLCV。
生产环境可替换为聚宽/米筐/Tushare 等。
"""
from datetime import datetime, timezone
from typing import Any

import pandas as pd
import requests

from .base import DataSource

YAHOO_DOWNLOAD_URL = "https://query1.finance.yahoo.com/v7/finance/download"


class YahooStockDataSource(DataSource):
    name = "yahoo"

    def __init__(self, base_url: str = YAHOO_DOWNLOAD_URL) -> None:
        self.base_url = base_url

    def list_assets(self) -> list[str]:
        """常见股票/指数代码示例；实际可由配置或外部列表提供。"""
        return [
            "AAPL", "MSFT", "GOOGL", "AMZN", "META",
            "000001.SZ", "600519.SS", "0700.HK", "SPY", "QQQ",
        ]

    def fetch(
        self,
        asset: str,
        fields: list[str],
        date_range: tuple[str, str],
        **kwargs: Any,
    ) -> pd.DataFrame:
        start_s, end_s = date_range
        start_ts = int(datetime.strptime(start_s, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
        end_ts = int(datetime.strptime(end_s, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
        url = f"{self.base_url}/{asset}"
        params = {"period1": start_ts, "period2": end_ts, "interval": "1d", "events": "history"}
        try:
            r = requests.get(url, params=params, timeout=30)
            r.raise_for_status()
        except Exception as e:
            return pd.DataFrame(columns=["date", "asset"] + fields)
        df = pd.read_csv(pd.io.common.BytesIO(r.content))
        if df.empty or "Date" not in df.columns:
            return pd.DataFrame(columns=["date", "asset"] + fields)
        df["date"] = pd.to_datetime(df["Date"]).dt.tz_localize(None)
        df["asset"] = asset
        col_map = {"open": "Open", "high": "High", "low": "Low", "close": "Close", "volume": "Volume"}
        out = df[["date", "asset"]].copy()
        for f in fields:
            if f in col_map and col_map[f] in df.columns:
                out[f] = pd.to_numeric(df[col_map[f]], errors="coerce")
        out = out.dropna(subset=["date"]).drop_duplicates(subset=["date"]).sort_values("date").reset_index(drop=True)
        return out
