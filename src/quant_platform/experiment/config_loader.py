"""
实验配置：从 YAML/JSON 加载 date_range、assets、信号/成本配置路径等
"""
from pathlib import Path
from typing import Any, Optional, Union

import yaml
import json


def load_experiment_config(path: Union[str, Path]) -> dict[str, Any]:
    """加载实验配置；返回字典，键可为 date_range, assets, signal_config_path, cost_config_path, report_dir 等。"""
    path = Path(path)
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    if path.suffix in (".yaml", ".yml"):
        data = yaml.safe_load(text) or {}
    elif path.suffix == ".json":
        data = json.loads(text)
    else:
        return {}
    # 路径类字段若为相对路径，转为相对于 config 文件所在目录
    base = path.parent
    for key in ("signal_config_path", "cost_config_path", "pipeline_config_path"):
        if key in data and data[key] and not Path(data[key]).is_absolute():
            data[key] = str(base / data[key])
    return data


def run_experiment_from_config(
    config_path: Union[str, Path],
    experiment_id: Optional[str] = None,
    report_dir: Optional[Path] = None,
    **overrides: Any,
) -> dict[str, Any]:
    """从配置文件运行实验；overrides 可覆盖配置项。"""
    from .runner import run_experiment

    config = load_experiment_config(config_path)
    config.update(overrides)
    date_range = tuple(config.get("date_range", ["2022-01-01", "2024-12-31"]))[:2]
    return run_experiment(
        experiment_id=config.get("experiment_id") or experiment_id,
        date_range=date_range,
        assets=config.get("assets"),
        pipeline_config_path=config.get("pipeline_config_path"),
        signal_config_path=config.get("signal_config_path"),
        cost_config_path=config.get("cost_config_path"),
        report_dir=config.get("report_dir") or report_dir,
        data_version=config.get("data_version"),
    )
