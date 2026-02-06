"""
统一数据访问 API
load_data(asset, fields, date_range) -> DataFrame，索引为 date + asset。
所有下游模块仅通过此接口取数，禁止直接读原始文件。
"""
from pathlib import Path
from typing import Optional, Union

import pandas as pd

from .layers import get_data_root, read_parquet, research_path
from .sources import BinanceDataSource, DataSource, OKXDataSource, YahooStockDataSource

# 默认数据源路由：资产前缀或后缀决定使用哪个源
_DEFAULT_SOURCES: list[DataSource] = [
    BinanceDataSource(),
    OKXDataSource(),
    YahooStockDataSource(),
]


def _resolve_source(asset: str, sources: list[DataSource]) -> Optional[DataSource]:
    for src in sources:
        if src.supports(asset):
            return src
    return None


def load_data(
    asset: Union[str, list[str]],
    fields: list[str],
    date_range: tuple[str, str],
    layer: str = "research",
    version: Optional[str] = None,
    sources: Optional[list[DataSource]] = None,
) -> pd.DataFrame:
    """
    从研究层（或指定层）加载数据，返回统一格式 DataFrame。
    索引为 date（日期）与 asset（资产）；列为 fields。
    若研究层无数据则回退到从数据源拉取并标准化（仅当 layer 允许时）。
    """
    if isinstance(asset, str):
        assets = [asset]
    else:
        assets = list(asset)
    sources = sources or _DEFAULT_SOURCES
    root = get_data_root()
    if layer == "research":
        rpath = research_path(version)
        # 尝试从已存在的研究层 Parquet 读取
        dfs = []
        for a in assets:
            # 研究层按 asset 子目录或分区存储
            for pattern in [rpath / f"asset={a}", rpath / a, rpath / f"{a}.parquet"]:
                p = Path(pattern)
                if p.exists():
                    df = read_parquet(p)
                    if "asset" not in df.columns:
                        df["asset"] = a
                    if "date" in df.columns and not pd.api.types.is_datetime64_any_dtype(df["date"]):
                        df["date"] = pd.to_datetime(df["date"])
                    dfs.append(df)
                    break
        if dfs:
            out = pd.concat(dfs, ignore_index=True)
            cols = ["date", "asset"] + [c for c in fields if c in out.columns]
            out = out[[c for c in cols if c in out.columns]].copy()
            out = out.sort_values(["date", "asset"]).reset_index(drop=True)
            start, end = date_range
            out = out[out["date"] >= pd.Timestamp(start)]
            out = out[out["date"] <= pd.Timestamp(end)]
            if not out.empty:
                out = out.set_index(["date", "asset"])
                return out
    # 回退：从数据源拉取并标准化
    all_dfs = []
    for a in assets:
        src = _resolve_source(a, sources)
        if src is None:
            continue
        df = src.fetch(a, fields, date_range)
        if df.empty:
            continue
        df = df.rename(columns={c: c for c in df.columns})
        all_dfs.append(df)
    if not all_dfs:
        empty = pd.DataFrame(columns=["date", "asset"] + fields)
        empty["date"] = pd.to_datetime(empty["date"])
        return empty.set_index(["date", "asset"]) if "asset" in empty.columns else empty
    out = pd.concat(all_dfs, ignore_index=True)
    out = out.sort_values(["date", "asset"]).reset_index(drop=True)
    out = out.set_index(["date", "asset"])
    return out
