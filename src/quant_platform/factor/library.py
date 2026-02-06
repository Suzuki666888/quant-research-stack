"""
因子库存储
因子时序写入研究层（Parquet），元数据记录因子定义、评估摘要、版本。
"""
from pathlib import Path
from typing import Any, Optional

import pandas as pd

from quant_platform.data.layers import research_path, write_parquet, read_parquet
from quant_platform.data.metadata import get_metadata_store


def save_factor_to_library(
    factor_df: pd.DataFrame,
    factor_name: str,
    version: Optional[str] = None,
    metadata: Optional[dict[str, Any]] = None,
) -> str:
    """
    将因子 DataFrame（MultiIndex date, asset）写入研究层因子库。
    factor_df 列为因子名或单列；version 为数据版本，默认时间戳。
    """
    from datetime import datetime

    version = version or datetime.utcnow().strftime("%Y%m%d%H%M%S")
    rpath = research_path(version) / "factors"
    rpath.mkdir(parents=True, exist_ok=True)
    out = factor_df.copy()
    if not isinstance(out.index, pd.MultiIndex):
        out = out.reset_index()
    if out.index.names != ["date", "asset"] and out.index.names != ("date", "asset"):
        if "date" in out.columns and "asset" in out.columns:
            pass
        else:
            out = out.reset_index()
    if "date" not in out.columns and out.index.names:
        out = out.reset_index()
    out_path = rpath / f"{factor_name}.parquet"
    write_parquet(out, out_path)
    meta = get_metadata_store()
    meta.register_data_version(
        f"{version}_factor_{factor_name}",
        "research",
        script_version=version,
        assets=list(out["asset"].unique()) if "asset" in out.columns else None,
    )
    return version


def load_factor_from_library(
    factor_name: str,
    version: str,
    date_range: Optional[tuple[str, str]] = None,
) -> pd.DataFrame:
    """从因子库读取因子序列，可选按日期过滤。"""
    rpath = research_path(version) / "factors" / f"{factor_name}.parquet"
    if not rpath.exists():
        return pd.DataFrame()
    df = read_parquet(rpath)
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
        if date_range:
            df = df[df["date"] >= pd.Timestamp(date_range[0])]
            df = df[df["date"] <= pd.Timestamp(date_range[1])]
    if "date" in df.columns and "asset" in df.columns:
        df = df.set_index(["date", "asset"])
    return df
