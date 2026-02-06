"""实验对比测试"""
import os
import tempfile
from pathlib import Path
import pytest


@pytest.fixture
def temp_db():
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    yield path
    try:
        os.unlink(path)
    except Exception:
        pass


def test_compare_experiments(temp_db):
    from quant_platform.data.metadata import MetadataStore, get_metadata_store
    import quant_platform.data.metadata as meta
    meta._store = None
    store = MetadataStore(Path(temp_db))
    store.record_experiment("exp_a", config_snapshot={}, summary_metrics={"sharpe_ratio": 0.5, "total_return": 0.1})
    store.record_experiment("exp_b", config_snapshot={}, summary_metrics={"sharpe_ratio": 0.8, "total_return": 0.15})
    meta._store = store
    from quant_platform.experiment import compare_experiments
    result = compare_experiments("exp_a", "exp_b")
    assert "a" in result and "b" in result and "comparison" in result
    assert result["comparison"]["sharpe_ratio"]["a"] == 0.5
    assert result["comparison"]["sharpe_ratio"]["b"] == 0.8
    assert result["comparison"]["sharpe_ratio"]["diff"] == pytest.approx(0.3)
    meta._store = None


def test_compare_experiments_not_found(temp_db):
    from quant_platform.data.metadata import MetadataStore
    import quant_platform.data.metadata as meta
    meta._store = None
    store = MetadataStore(Path(temp_db))
    store.record_experiment("exp_a", config_snapshot={})
    meta._store = store
    from quant_platform.experiment import compare_experiments
    result = compare_experiments("exp_a", "nonexistent")
    assert "error" in result
    meta._store = None
