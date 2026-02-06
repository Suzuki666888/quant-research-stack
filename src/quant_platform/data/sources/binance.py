"""
Binance 现货 K 线数据源适配器
使用 Binance 公开 API 获取日频 OHLCV，无需 API Key。
"""
from datetime import datetime, timezone
from typing import Any

import pandas as pd
import requests

from .base import DataSource

BINANCE_KLINES_URL = "https://api.binance.com/api/v3/klines"
FIELD_MAP = {
    "open": 1,
    "high": 2,
    "low": 3,
    "close": 4,
    "volume": 5,
}


class BinanceDataSource(DataSource):
    name = "binance"

    def __init__(self, base_url: str = BINANCE_KLINES_URL) -> None:
        self.base_url = base_url

    def list_assets(self) -> list[str]:
        """返回常用交易对列表；实际可调用 exchangeInfo 扩展。"""
        resp = requests.get(
            "https://api.binance.com/api/v3/exchangeInfo", timeout=10
        )
        resp.raise_for_status()
        data = resp.json()
        return [s["symbol"] for s in data.get("symbols", []) if s["status"] == "TRADING"]

    def fetch(
        self,
        asset: str,
        fields: list[str],
        date_range: tuple[str, str],
        interval: str = "1d",
        **kwargs: Any,
    ) -> pd.DataFrame:
        start_s, end_s = date_range
        start_ts = int(datetime.strptime(start_s, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000)
        end_ts = int(datetime.strptime(end_s, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000)
        params = {
            "symbol": asset,
            "interval": interval,
            "startTime": start_ts,
            "endTime": end_ts,
            "limit": 1000,
        }
        all_rows: list[list] = []
        while True:
            r = requests.get(self.base_url, params=params, timeout=30)
            r.raise_for_status()
            rows = r.json()
            if not rows:
                break
            all_rows.extend(rows)
            if len(rows) < 1000:
                break
            params["startTime"] = rows[-1][0] + 1
            if params["startTime"] >= end_ts:
                break
        if not all_rows:
            return pd.DataFrame(columns=["date", "asset"] + fields)
        df = pd.DataFrame(
            all_rows,
            columns=[
                "open_time", "open", "high", "low", "close", "volume",
                "close_time", "quote_volume", "trades", "taker_buy_base",
                "taker_buy_quote", "ignore",
            ],
        )
        df["date"] = pd.to_datetime(df["open_time"], unit="ms").dt.tz_localize(None).dt.normalize()
        df["asset"] = asset
        out = df[["date", "asset"]].copy()
        for f in fields:
            if f in FIELD_MAP:
                col = ["open", "high", "low", "close", "volume"][FIELD_MAP[f] - 1]
                out[f] = pd.to_numeric(df[col], errors="coerce")
        out = out.drop_duplicates(subset=["date"]).sort_values("date").reset_index(drop=True)
        return out
