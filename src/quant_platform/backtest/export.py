"""
回测结果导出：净值、日收益、交易明细、指标 写入 CSV/JSON
"""
import json
from pathlib import Path
from typing import Optional, Union

from .engine import BacktestResult


def export_result(
    result: BacktestResult,
    output_dir: Union[str, Path],
    *,
    prefix: str = "",
) -> dict[str, str]:
    """
    将回测结果导出到目录：nav.csv, daily_returns.csv, trades.csv, metrics.json。
    返回各文件路径字典。
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    if prefix:
        prefix = prefix.rstrip("_") + "_"
    if result.nav is not None and len(result.nav) > 0:
        p = output_dir / f"{prefix}nav.csv"
        result.nav.to_csv(p, index=True)
        paths["nav"] = str(p)
    if result.daily_returns is not None and len(result.daily_returns) > 0:
        p = output_dir / f"{prefix}daily_returns.csv"
        result.daily_returns.to_csv(p, index=True)
        paths["daily_returns"] = str(p)
    if result.trades is not None and len(result.trades) > 0:
        p = output_dir / f"{prefix}trades.csv"
        result.trades.to_csv(p, index=False)
        paths["trades"] = str(p)
    if result.metrics:
        p = output_dir / f"{prefix}metrics.json"
        # 仅保留可 JSON 序列化的值
        clean = {k: (float(v) if isinstance(v, (int, float)) else v) for k, v in result.metrics.items() if isinstance(v, (int, float, str, type(None)))}
        p.write_text(json.dumps(clean, indent=2, ensure_ascii=False), encoding="utf-8")
        paths["metrics"] = str(p)
    return paths

