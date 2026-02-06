"""
流水线配置：YAML/JSON 实验参数
"""
import json
from pathlib import Path
from typing import Any, Union

import yaml


def load_pipeline_config(path: Union[str, Path]) -> dict[str, Any]:
    path = Path(path)
    if not path.exists():
        return {}
    text = path.read_text(encoding="utf-8")
    if path.suffix in (".yaml", ".yml"):
        return yaml.safe_load(text) or {}
    if path.suffix == ".json":
        return json.loads(text)
    return {}
