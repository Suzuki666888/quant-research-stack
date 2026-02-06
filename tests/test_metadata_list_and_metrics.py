"""元数据 list_experiments 与 summary_metrics 测试"""
import os
import tempfile
import pytest
from pathlib import Path


@pytest.fixture
def temp_db():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    yield path
    try:
        os.unlink(path)
    except Exception:
        pass


def test_list_experiments_empty(temp_db):
    from quant_platform.data.metadata import MetadataStore
    store = MetadataStore(Path(temp_db))
    assert store.list_experiments(limit=10) == []


def test_record_and_list_with_summary_metrics(temp_db):
    from quant_platform.data.metadata import MetadataStore
    store = MetadataStore(Path(temp_db))
    store.record_experiment(
        "exp1",
        config_snapshot={"assets": ["BTC"]},
        summary_metrics={"sharpe_ratio": 0.5, "total_return": 0.1},
    )
    store.record_experiment("exp2", summary_metrics={"sharpe_ratio": 0.3})
    listed = store.list_experiments(limit=10)
    assert len(listed) == 2
    one = next(r for r in listed if r["experiment_id"] == "exp1")
    assert one.get("summary_metrics") is not None
    assert one["summary_metrics"].get("sharpe_ratio") == 0.5
    rec = store.get_experiment("exp1")
    assert rec["summary_metrics"]["total_return"] == 0.1
