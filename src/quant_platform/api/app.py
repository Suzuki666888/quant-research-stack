"""
FastAPI 后端：数据、回测、报告等 API；身份与权限占位。
"""
import os
from pathlib import Path
from typing import Any, Optional

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

# 确保可导入各模块（从项目根或 src 运行）
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

app = FastAPI(title="Quant Research Platform API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# 静态页（仪表盘）与报告目录
_project_root = Path(__file__).resolve().parents[3]
_static = _project_root / "static"
_reports_dir = Path(os.environ.get("QUANT_REPORTS_DIR", _project_root / "reports"))

if _static.exists():
    app.mount("/static", StaticFiles(directory=str(_static)), name="static")
    from fastapi.responses import FileResponse
    @app.get("/dashboard")
    def dashboard():
        return FileResponse(_static / "index.html")


@app.get("/reports/{experiment_id}")
def get_report(experiment_id: str):
    """返回实验报告 HTML 文件（若存在）。"""
    from fastapi.responses import FileResponse
    path = _reports_dir / f"{experiment_id}.html"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(path, media_type="text/html")


# ---------- 请求/响应模型 ----------
class LoadDataRequest(BaseModel):
    assets: list[str]
    fields: list[str]
    date_range: list[str]
    layer: Optional[str] = "research"
    version: Optional[str] = None


class BacktestRequest(BaseModel):
    config: Optional[dict[str, Any]] = None
    experiment_id: Optional[str] = None


class ExperimentRunRequest(BaseModel):
    """提交端到端实验：可传 config 文件路径或内联参数"""
    config_path: Optional[str] = None
    experiment_id: Optional[str] = None
    date_range: Optional[list[str]] = None
    assets: Optional[list[str]] = None
    signal_config_path: Optional[str] = None
    cost_config_path: Optional[str] = None
    report_dir: Optional[str] = None


# ---------- 依赖：可选鉴权 ----------
def get_current_user() -> Optional[str]:
    """占位：后续接 OAuth2/JWT。"""
    return None


# ---------- 路由 ----------
@app.get("/")
def root():
    return {"service": "Quant Research Platform API", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/data/load")
def api_load_data(req: LoadDataRequest):
    """加载数据，返回 JSON 序列化的 DataFrame（可限制行数）。"""
    try:
        from quant_platform.data import load_data
        df = load_data(
            asset=req.assets,
            fields=req.fields,
            date_range=tuple(req.date_range[:2]),
            layer=req.layer or "research",
            version=req.version,
        )
        if df.empty:
            return {"data": [], "shape": [0, 0]}
        # 返回前 1000 行避免 payload 过大
        out = df.head(1000).reset_index()
        if "date" in out.columns:
            out["date"] = out["date"].astype(str)
        return {"data": out.to_dict(orient="records"), "shape": list(df.shape)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/experiments")
def list_experiments(limit: int = 50):
    """实验列表，按创建时间倒序。"""
    try:
        from quant_platform.data import get_metadata_store
        store = get_metadata_store()
        return store.list_experiments(limit=limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/experiments/compare")
def api_compare_experiments(id_a: str, id_b: str):
    """对比两个实验的元数据与汇总指标。"""
    try:
        from quant_platform.experiment import compare_experiments
        result = compare_experiments(id_a, id_b)
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/experiments/{experiment_id}")
def get_experiment(experiment_id: str):
    """查询实验元数据。"""
    try:
        from quant_platform.data import get_metadata_store
        store = get_metadata_store()
        rec = store.get_experiment(experiment_id)
        if rec is None:
            raise HTTPException(status_code=404, detail="Experiment not found")
        return rec
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/experiment/run")
def api_experiment_run(req: ExperimentRunRequest):
    """提交端到端实验（同步执行）。可传 config_path 或内联 date_range、assets 等。"""
    try:
        from pathlib import Path
        from quant_platform.experiment.runner import run_experiment
        from quant_platform.experiment.config_loader import run_experiment_from_config

        if req.config_path:
            result = run_experiment_from_config(
                req.config_path,
                experiment_id=req.experiment_id,
                report_dir=Path(req.report_dir) if req.report_dir else None,
            )
        else:
            date_range = tuple(req.date_range[:2]) if req.date_range else ("2022-01-01", "2024-12-31")
            result = run_experiment(
                experiment_id=req.experiment_id,
                date_range=date_range,
                assets=req.assets,
                signal_config_path=Path(req.signal_config_path) if req.signal_config_path else None,
                cost_config_path=Path(req.cost_config_path) if req.cost_config_path else None,
                report_dir=Path(req.report_dir) if req.report_dir else None,
            )
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/backtest/run")
def api_backtest_run(req: BacktestRequest):
    """
    提交回测任务（同步执行并返回结果摘要）。
    生产环境可改为异步任务队列 + 轮询结果。
    """
    try:
        from quant_platform.data import load_data
        from quant_platform.backtest import BacktestEngine, BacktestConfig
        from quant_platform.cost import CostModel
        from quant_platform.portfolio import optimize_weights, PortfolioOptimizationConfig

        config = req.config or {}
        date_range = config.get("date_range", ["2022-01-01", "2024-12-31"])
        assets = config.get("assets", ["BTCUSDT", "AAPL"])
        # 简化：直接加载价格并等权
        df = load_data(assets, ["close", "volume"], tuple(date_range[:2]), layer="research")
        if df.empty:
            raise ValueError("No data loaded")
        if "close" in df.columns:
            prices = df["close"].unstack(level="asset")
        else:
            prices = df.iloc[:, 0].unstack(level="asset")
        volumes = df["volume"].unstack(level="asset") if "volume" in df.columns else None
        n = len(assets)
        target_weights = pd.DataFrame(
            {a: 1.0 / n for a in prices.columns},
            index=prices.index,
        )
        engine = BacktestEngine(BacktestConfig(cost_model=CostModel()))
        result = engine.run(
            target_weights,
            prices,
            volumes,
            experiment_id=req.experiment_id,
        )
        return {
            "experiment_id": req.experiment_id,
            "metrics": result.metrics,
            "nav_dates": result.nav.index.astype(str).tolist()[:100],
            "nav_values": result.nav.tolist()[:100],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
