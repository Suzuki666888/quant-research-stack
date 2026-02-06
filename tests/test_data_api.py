"""Data API 与元数据测试"""
import pytest
import pandas as pd

# 需在项目根或 src 下运行：PYTHONPATH=src pytest tests/


@pytest.fixture(autouse=True)
def set_env(tmp_path):
    import os
    os.environ["QUANT_DATA_ROOT"] = str(tmp_path)
    os.environ["QUANT_METADATA_DB"] = str(tmp_path / "meta.db")
    yield
    for k in ("QUANT_DATA_ROOT", "QUANT_METADATA_DB"):
        os.environ.pop(k, None)


def test_metadata_store():
    from quant_platform.data.metadata import MetadataStore
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        path = f.name
    store = MetadataStore(path)
    store.register_data_version("v1", "raw", date_start="2020-01-01", date_end="2020-12-31")
    store.record_experiment("exp1", data_version="v1", code_commit="abc123")
    rec = store.get_experiment("exp1")
    assert rec is not None
    assert rec["data_version"] == "v1"
    assert rec["code_commit"] == "abc123"


def test_load_data_empty_research_layer():
    """研究层无数据时，load_data 回退到数据源；若无网络则可能返回空或少量列"""
    from quant_platform.data import load_data
    # 不指定 version，研究层默认路径下无我们写的 Parquet，会回退到 source
    df = load_data("BTCUSDT", ["close"], ("2022-01-01", "2022-01-10"), layer="research")
    # 有网络时可能有数据，无网络时为空
    assert isinstance(df, pd.DataFrame)
    if not df.empty:
        assert "close" in df.columns or df.index.names in (["date", "asset"], ("date", "asset"))
