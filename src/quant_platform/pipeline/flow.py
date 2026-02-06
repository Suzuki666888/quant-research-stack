"""
Prefect 流水线：拉取原始 -> 清洗 -> 研究层
每次运行记录 data_version, code_commit, config 到实验表。
"""
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, Union

import pandas as pd
from prefect import flow, task
from prefect.task_runners import SequentialTaskRunner

from quant_platform.data import get_metadata_store
from quant_platform.data.api import load_data
from quant_platform.data.layers import (
    raw_path,
    processed_path,
    research_path,
    write_parquet,
)
from quant_platform.data.sources import BinanceDataSource, YahooStockDataSource

from .config import load_pipeline_config


def _code_commit() -> Optional[str]:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=Path(__file__).resolve().parents[2],
            text=True,
        ).strip()[:12]
    except Exception:
        return None


@task
def fetch_raw(assets: list[str], date_range: tuple[str, str], config: dict[str, Any]) -> str:
    """拉取原始数据并写入 raw 层，返回版本号（时间戳）。"""
    version = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    rpath = raw_path(version)
    rpath.mkdir(parents=True, exist_ok=True)
    fields = config.get("fields", ["open", "high", "low", "close", "volume"])
    sources = [BinanceDataSource(), YahooStockDataSource()]
    for asset in assets:
        for src in sources:
            if not src.supports(asset):
                continue
            df = src.fetch(asset, fields, date_range)
            if df.empty:
                continue
            write_parquet(df, rpath / f"{asset}.parquet")
            break
    meta = get_metadata_store()
    meta.register_data_version(
        version,
        "raw",
        date_start=date_range[0],
        date_end=date_range[1],
        assets=assets,
    )
    return version


@task
def clean_and_processed(raw_version: str, config: dict[str, Any]) -> str:
    """清洗标准化，写入 processed 层。"""
    proc_version = f"{raw_version}_p"
    from quant_platform.data.layers import read_parquet

    rpath = raw_path(raw_version)
    ppath = processed_path(proc_version)
    ppath.mkdir(parents=True, exist_ok=True)
    for f in rpath.glob("*.parquet"):
        df = read_parquet(f)
        if df.empty:
            continue
        df = df.dropna(subset=["date"])
        for col in ["open", "high", "low", "close", "volume"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        df = df.dropna(how="all", subset=["open", "high", "low", "close"])
        asset = f.stem
        write_parquet(df, ppath / f"{asset}.parquet")
    meta = get_metadata_store()
    meta.register_data_version(
        proc_version,
        "processed",
        source_version=raw_version,
        script_version=_code_commit(),
    )
    return proc_version


@task
def build_research(processed_version: str, config: dict[str, Any]) -> str:
    """研究层：对齐时间戳与格式，写出研究层 Parquet。"""
    from quant_platform.data.layers import read_parquet

    ppath = processed_path(processed_version)
    rpath = research_path(processed_version)
    rpath.mkdir(parents=True, exist_ok=True)
    for f in ppath.glob("*.parquet"):
        df = read_parquet(f)
        if df.empty:
            continue
        df["date"] = pd.to_datetime(df["date"]).dt.normalize()
        asset = f.stem
        (rpath / f"asset={asset}").mkdir(parents=True, exist_ok=True)
        write_parquet(df, rpath / f"asset={asset}" / "data.parquet")
    meta = get_metadata_store()
    meta.register_data_version(
        processed_version,
        "research",
        source_version=processed_version,
        script_version=_code_commit(),
    )
    return processed_version


@flow(task_runner=SequentialTaskRunner())
def run_pipeline(
    config_path: Optional[Union[str, Path]] = None,
    experiment_id: Optional[str] = None,
) -> dict[str, Any]:
    """
    执行端到端流水线：raw -> processed -> research，并记录实验。
    """
    config = {}
    if config_path:
        config = load_pipeline_config(config_path)
    date_range = tuple(config.get("date_range", ["2020-01-01", "2024-12-31"]))[:2]
    assets = config.get("assets", ["BTCUSDT", "AAPL"])
    raw_v = fetch_raw(assets, date_range, config)
    proc_v = clean_and_processed(raw_v, config)
    research_v = build_research(proc_v, config)
    eid = experiment_id or f"exp_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    get_metadata_store().record_experiment(
        eid,
        data_version=research_v,
        code_commit=_code_commit(),
        config_snapshot=config,
    )
    return {
        "experiment_id": eid,
        "data_version": research_v,
        "raw_version": raw_v,
        "processed_version": proc_v,
    }
