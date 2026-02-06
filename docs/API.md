# API 约定

## 实验与报告

- `GET /api/experiments` — 实验列表（按创建时间倒序，可选 `?limit=50`）
- `GET /api/experiments/compare?id_a=...&id_b=...` — 对比两个实验的元数据与汇总指标
- `GET /api/experiments/{experiment_id}` — 实验元数据
- `POST /api/experiment/run` — 提交端到端实验（body: `config_path` 或 `date_range`、`assets`、`signal_config_path`、`cost_config_path`、`report_dir`）
- `GET /reports/{experiment_id}` — 查看实验报告 HTML

---

# Data API 约定

## load_data(asset, fields, date_range, layer?, version?)

- **入参**
  - `asset`: 单个资产代码或资产列表（如 `"BTCUSDT"` 或 `["BTCUSDT","AAPL"]`）
  - `fields`: 字段列表，如 `["open","high","low","close","volume"]`
  - `date_range`: `(start_date, end_date)` 字符串，格式 `YYYY-MM-DD`
  - `layer`: 数据层，默认 `"research"`
  - `version`: 数据版本，可选
- **出参**: `pandas.DataFrame`，索引为 `(date, asset)`，列为 `fields`
- **数据频率**: 日频
- **缺失值**: 未提供字段或无数据时列为空或 NaN；下游需自行处理

## 团队约定

- 所有下游模块仅通过 Data API 取数，禁止直接读原始文件。
- 数据版本与实验元数据贯穿全链路；每次流水线运行记录 `data_version`、`code_commit`、`config_snapshot`。
