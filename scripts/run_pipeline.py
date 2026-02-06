#!/usr/bin/env python3
"""一键运行流水线（示例配置）"""
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))

if __name__ == "__main__":
    from quant_platform.pipeline import run_pipeline
    cfg = root / "config" / "pipeline_example.yaml"
    result = run_pipeline(config_path=cfg)
    print("Pipeline result:", result)
