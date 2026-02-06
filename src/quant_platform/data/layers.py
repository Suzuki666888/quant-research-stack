"""
分层数据存储：Raw -> Processed -> Research
使用 Parquet + 分区目录，统一时间戳与格式。
"""
from pathlib import Path
from typing import Optional

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

# 默认数据根目录；可通过环境变量 QUANT_DATA_ROOT 覆盖
DEFAULT_DATA_ROOT = Path(__file__).resolve().parents[2] / "data"
LAYERS = ("raw", "processed", "research")


def get_data_root() -> Path:
    import os
    return Path(os.environ.get("QUANT_DATA_ROOT", DEFAULT_DATA_ROOT))


def _layer_path(layer: str, version: Optional[str] = None) -> Path:
    root = get_data_root()
    p = root / layer
    if version:
        p = p / version
    p.mkdir(parents=True, exist_ok=True)
    return p


def raw_path(version: Optional[str] = None) -> Path:
    return _layer_path("raw", version)


def processed_path(version: Optional[str] = None) -> Path:
    return _layer_path("processed", version)


def research_path(version: Optional[str] = None) -> Path:
    return _layer_path("research", version)


def write_parquet(df: pd.DataFrame, path: Path, partition_cols: Optional[list[str]] = None) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if partition_cols and set(partition_cols).issubset(df.columns):
        table = pa.Table.from_pandas(df, preserve_index=False)
        pq.write_to_dataset(table, path, partition_cols=partition_cols)
    else:
        df.to_parquet(path, index=False)


def read_parquet(path: Path, filters: Optional[list] = None) -> pd.DataFrame:
    path = Path(path)
    if path.is_dir():
        return pd.read_parquet(path, filters=filters)
    return pd.read_parquet(path)


def list_parquet_partitions(base: Path, partition_col: str = "date") -> list[str]:
    """列出某分区列下的所有分区值（如日期）。"""
    base = Path(base)
    if not base.is_dir():
        return []
    parts = []
    for d in base.iterdir():
        if d.is_dir() and d.name.startswith(f"{partition_col}="):
            parts.append(d.name.split("=", 1)[1])
    return sorted(parts)
