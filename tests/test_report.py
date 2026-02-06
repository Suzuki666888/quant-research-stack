"""报告模块测试"""
import pandas as pd
import pytest
from pathlib import Path
import tempfile
from quant_platform.report import generate_report


def test_generate_report_minimal():
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "report.html"
        nav = pd.Series([1.0, 1.02, 1.01, 1.03], index=pd.date_range("2022-01-01", periods=4, freq="D"))
        generate_report(out, nav=nav, metrics={"sharpe_ratio": 0.5}, title="Test")
        assert out.exists()
        content = out.read_text(encoding="utf-8")
        assert "Test" in content
        assert "sharpe_ratio" in content or "0.5" in content
