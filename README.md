# Quant Research Platform · 研究级量化策略平台

<p align="center">
  <strong>多资产 · 可复现 · 流水线化 · 从研究到归因一站式</strong>
</p>

<p align="center">
  <a href="#-特性">特性</a> •
  <a href="#-快速开始">快速开始</a> •
  <a href="#-架构">架构</a> •
  <a href="#-使用方式">使用方式</a> •
  <a href="#-api-与仪表盘">API</a> •
  <a href="#-测试与质量">测试</a> •
  <a href="#-文档与配置">文档</a>
</p>

---

## 简介

**Quant Research Platform** 是一套面向**日频量化研究**的模块化平台：从多源数据接入、因子计算、信号融合、组合优化，到回测、风险归因与自动报告，全流程可配置、可追溯、可复现。支持**加密货币**（Binance / OKX）、**美股 / A 股 / 港股**等多资产与多数据源，通过统一 Data API 与分层数据架构，确保「研究所见即生产所得」，为策略迭代与团队协作提供坚实基础。

适用于量化团队内部研究、策略对比（Baseline vs 改进）、以及未来向 SaaS 或机构级系统演进。

---

## ✨ 特性

| 维度 | 能力 |
|------|------|
| **数据与流水线** | 分层存储（Raw → Processed → Research）、统一 `load_data()` API、多数据源适配（Binance / OKX / Yahoo）、Prefect 流水线调度、数据版本与实验谱系追踪 |
| **因子研究** | 截面/时序因子计算、IC/IR/分组收益评估、因子库与版本管理、Alphalens 风格分析 |
| **信号与组合** | 多因子融合（线性/排名）、信号检验与换手分析、CVXPy 组合优化、约束与多目标 |
| **回测与成本** | 日频矩阵回测、交易成本模型（佣金/滑点/冲击）、可选基准收益与相对指标（Beta、跟踪误差、IR）、结果导出 CSV/JSON |
| **归因与报告** | Brinson 业绩归因、因子风险贡献、风险指标（波动/回撤/夏普等）、模板化 HTML 报告、净值与回撤图表 |
| **协作与扩展** | 实验元数据与汇总指标持久化、**实验对比**（并排指标与差异）、REST API、Web 仪表盘、CLI、YAML 配置驱动 |

---

## 🚀 快速开始

### 环境要求

- **Python ≥ 3.10**
- 建议使用虚拟环境（venv / conda）或 Docker 保证依赖一致

### 安装

```bash
git clone https://github.com/YOUR_USERNAME/quant-research-platform.git
cd quant-research-platform
pip install -e .
# 或
pip install -r requirements.txt
```

### 一键端到端实验（推荐）

从数据加载到报告生成一条龙：

```bash
quant-platform run-experiment --config config/experiment_example.yaml
# 或指定参数
quant-platform run-experiment --start 2022-06-01 --end 2024-06-01 --assets BTCUSDT,ETHUSDT,AAPL --signal-config --cost-config
```

或使用 Python：

```python
from quant_platform.experiment import run_experiment

result = run_experiment(
    date_range=("2022-06-01", "2024-06-01"),
    assets=["BTCUSDT", "ETHUSDT", "AAPL"],
    signal_config_path="config/signal_example.yaml",
    cost_config_path="config/cost_default.yaml",
    report_dir="reports",
)
# result["experiment_id"], result["metrics"], result["report_path"]
```

### 使用 Data API 取数

所有下游模块仅通过 Data API 取数，保证数据语义一致：

```python
from quant_platform.data import load_data

df = load_data(
    asset=["BTCUSDT", "AAPL"],
    fields=["open", "high", "low", "close", "volume"],
    date_range=("2022-01-01", "2024-12-31"),
    layer="research",
)
# 返回 DataFrame，索引为 (date, asset)，列为 fields
```

---

## 🏗 架构

整体数据流与模块关系如下（从数据到报告）：

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  数据与流水线 (Data & Pipeline)                                              │
│  Raw → Processed → Research · 多源适配 · 版本与实验元数据                     │
└───────────────────────────────────┬───────────────────────────────────────┘
                                      │ load_data(asset, fields, date_range)
                                      ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  因子研究     │  │  信号分析     │  │  交易成本     │
│  计算/评估/库  │→ │  融合/检验    │  │  模型/参数    │
└──────────────┘  └──────┬───────┘  └──────┬───────┘
                         │ 目标权重          │
                         ▼                  │
┌──────────────┐  ┌──────────────┐         │
│  组合优化     │→ │  回测引擎     │←────────┘
│  权重/约束    │  │  净值/成本/基准 │
└──────────────┘  └──────┬───────┘
                         │
                         ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  风险归因     │→ │  可视化与报告  │→ │  API/仪表盘   │
│  业绩/风险    │  │  图表/HTML    │  │  实验列表/对比 │
└──────────────┘  └──────────────┘  └──────────────┘
```

- **数据层**：统一 Data API，禁止下游直接读原始文件；数据版本与实验记录贯穿全链路。
- **研究层**：因子 → 信号 → 权重 → 回测 → 归因 → 报告，各环节可配置、可替换（如不同因子库、不同成本模型）。
- **协作层**：实验 ID、汇总指标持久化、实验对比、REST API 与 Web 仪表盘。

---

## 📖 使用方式

### CLI

安装后可使用命令行：

```bash
# 端到端实验（推荐使用配置文件）
quant-platform run-experiment --config config/experiment_example.yaml

# 指定日期与资产
quant-platform run-experiment --start 2022-06-01 --end 2024-06-01 --assets BTCUSDT,AAPL --signal-config --cost-config

# 数据流水线（拉取 → 清洗 → 研究层）
quant-platform run-pipeline --config config/pipeline_example.yaml
```

### 实验配置（YAML）

通过 YAML 统一管理实验参数，便于版本管理与复现：

```yaml
# config/experiment_example.yaml
date_range: ["2022-06-01", "2024-06-01"]
assets: [BTCUSDT, ETHUSDT, AAPL]
signal_config_path: signal_example.yaml
cost_config_path: cost_default.yaml
```

```python
from quant_platform.experiment import run_experiment_from_config

run_experiment_from_config("config/experiment_example.yaml", report_dir="reports")
```

### 实验对比

对两次实验的汇总指标做并排对比（如 Baseline vs 改进策略）：

```python
from quant_platform.experiment import compare_experiments

diff = compare_experiments("exp_20240101_120000", "exp_20240102_120000")
# diff["a"], diff["b"], diff["comparison"] 含各指标 a / b / diff
```

或通过 API：`GET /api/experiments/compare?id_a=...&id_b=...`

### 回测与导出

- 回测时传入**基准收益序列**可得到相对指标（Beta、跟踪误差、信息比率）：

```python
from quant_platform.backtest import BacktestEngine, BacktestConfig
from quant_platform.cost import CostModel

engine = BacktestEngine(BacktestConfig(cost_model=CostModel()))
result = engine.run(
    target_weights, prices, volumes,
    benchmark_returns=benchmark_daily_returns,
)
# result.metrics 含 beta, tracking_error, information_ratio
```

- 导出回测结果为 CSV/JSON：

```python
from quant_platform.backtest import export_result

paths = export_result(result, "output_dir")
# paths["nav"], paths["daily_returns"], paths["trades"], paths["metrics"]
```

---

## 🌐 API 与仪表盘

启动服务后，可访问 REST API 与 Web 仪表盘：

```bash
python scripts/run_api.py
# 默认 http://localhost:8000
```

| 入口 | 说明 |
|------|------|
| [http://localhost:8000/docs](http://localhost:8000/docs) | Swagger API 文档 |
| [http://localhost:8000/dashboard](http://localhost:8000/dashboard) | 仪表盘（实验列表、报告链接） |

主要接口示例：

- `POST /api/data/load` — 按资产、字段、日期加载数据  
- `GET /api/experiments` — 实验列表（含 `summary_metrics`）  
- `GET /api/experiments/compare?id_a=...&id_b=...` — 对比两实验  
- `POST /api/experiment/run` — 提交端到端实验（可传 `config_path` 或内联参数）  
- `GET /reports/{experiment_id}` — 查看实验报告 HTML  

---

## 📁 项目结构

```
quant-research-platform/
├── config/                 # 示例配置（流水线 / 信号 / 成本 / 实验）
├── docs/                   # API 约定、环境变量等文档
├── scripts/                # 启动脚本（API、流水线、实验）
├── static/                 # 仪表盘前端静态页
├── src/quant_platform/     # 核心包
│   ├── data/               # 数据 API、分层存储、多源适配、元数据
│   ├── pipeline/           # Prefect 流水线
│   ├── factor/             # 因子计算、评估、因子库
│   ├── signal/             # 信号流水线、融合、检验
│   ├── cost/               # 交易成本模型与配置加载
│   ├── portfolio/          # 组合优化（CVXPy）
│   ├── backtest/           # 回测引擎与导出
│   ├── attribution/        # 业绩与风险归因
│   ├── report/             # 报告与图表
│   ├── experiment/         # 端到端实验、配置、对比
│   ├── api/                # FastAPI 与仪表盘
│   └── cli.py              # CLI 入口
├── tests/                  # 单元与集成测试
├── pyproject.toml / requirements.txt
├── .env.example
└── README.md
```

---

## 🧪 测试与质量

```bash
PYTHONPATH=src pytest tests/ -v
```

当前覆盖：数据 API 与元数据、成本模型、因子计算与评估、信号融合与流水线、组合优化（需 cvxpy）、回测（含基准与导出）、归因、报告生成、实验对比等。  
详见 `tests/` 目录。

---

## 📋 文档与配置

- **环境变量**：[docs/ENV.md](docs/ENV.md)（`QUANT_DATA_ROOT`、`QUANT_METADATA_DB`、`QUANT_REPORTS_DIR` 等）  
- **配置示例**：复制 [.env.example](.env.example) 为 `.env` 并按需修改  
- **API 约定**：[docs/API.md](docs/API.md)（Data API、实验与报告接口）

---

## 📄 许可证

本项目采用 MIT 许可证，可用于学术研究与内部使用；商业化扩展请结合自身需求与合规要求。

---

## 致谢

基于 Python 数据科学生态（Pandas、NumPy、CVXPy、Prefect、FastAPI 等）构建，面向日频多资产量化研究场景设计，旨在提供可复现、可扩展、可协作的研究基础设施。

---

<p align="center">
  <sub>Quant Research Platform · 研究级量化策略平台</sub>
</p>
