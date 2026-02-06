"""
OKX 现货 K 线数据源适配器
使用 OKX API v5 公开接口获取日频 OHLCV，无需 API Key。
instId 格式为 BTC-USDT（带连字符）。
"""
from datetime import datetime, timezone
from typing import Any

import pandas as pd
import requests

from .base import DataSource

OKX_CANDLES_URL = "https://www.okx.com/api/v5/market/candles"
FIELD_MAP = {"open": 1, "high": 2, "low": 3, "close": 4, "volume": 5}


def _binance_to_okx_symbol(symbol: str) -> str:
    """BTCUSDT -> BTC-USDT"""
    if "-" in symbol:
        return symbol
    for quote in ["USDT", "USDC", "BUSD", "USD"]:
        if symbol.endswith(quote):
            base = symbol[: -len(quote)]
            return f"{base}-{quote}"
    return symbol


class OKXDataSource(DataSource):
    name = "okx"

    def __init__(self, base_url: str = OKX_CANDLES_URL) -> None:
        self.base_url = base_url

    def list_assets(self) -> list[str]:
        """返回常见交易对（OKX 格式 BTC-USDT）。"""
        try:
            r = requests.get(
                "https://www.okx.com/api/v5/public/instruments",
                params={"instType": "SPOT"},
                timeout=10,
            )
            r.raise_for_status()
            data = r.json()
            if data.get("code") != "0":
                return ["BTC-USDT", "ETH-USDT", "SOL-USDT"]
            return [x["instId"] for x in data.get("data", []) if x.get("state") == "live"][:500]
        except Exception:
            return ["BTC-USDT", "ETH-USDT", "SOL-USDT"]

    def supports(self, asset: str) -> bool:
        # 支持 OKX 格式（含 -）或常见 Binance 格式（如 BTCUSDT）
        if "-" in asset:
            return True
        return any(asset.endswith(q) for q in ["USDT", "USDC", "BUSD", "USD"])

    def fetch(
        self,
        asset: str,
        fields: list[str],
        date_range: tuple[str, str],
        interval: str = "1D",
        **kwargs: Any,
    ) -> pd.DataFrame:
        inst_id = _binance_to_okx_symbol(asset)
        start_ts = int(datetime.strptime(date_range[0], "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000)
        end_ts = int(datetime.strptime(date_range[1], "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000)
        all_rows = []
        after = end_ts
        while True:
            params = {"instId": inst_id, "bar": interval, "after": str(after), "limit": "100"}
            r = requests.get(self.base_url, params=params, timeout=30)
            r.raise_for_status()
            data = r.json()
            if data.get("code") != "0" or not data.get("data"):
                break
            rows = data["data"]
            for row in rows:
                # OKX 返回 [ts, o, h, l, c, vol, volCcy, volCcyQuote, confirm]
                all_rows.append(row)
            if len(rows) < 100:
                break
            after = int(rows[-1][0]) - 1
            if after < start_ts:
                break
        if not all_rows:
            return pd.DataFrame(columns=["date", "asset"] + fields)
        df = pd.DataFrame(
            all_rows,
            columns=["ts", "open", "high", "low", "close", "volume", "volCcy", "volCcyQuote", "confirm"],
        )
        df["date"] = pd.to_datetime(df["ts"].astype(int), unit="ms").dt.tz_localize(None).dt.normalize()
        df["asset"] = asset
        out = df[["date", "asset"]].copy()
        for f in fields:
            if f in FIELD_MAP:
                col = ["open", "high", "low", "close", "volume"][FIELD_MAP[f] - 1]
                out[f] = pd.to_numeric(df[col], errors="coerce")
        out = out.drop_duplicates(subset=["date"]).sort_values("date").reset_index(drop=True)
        return out
