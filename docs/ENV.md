# 环境变量说明

| 变量 | 说明 | 默认 |
|------|------|------|
| `QUANT_DATA_ROOT` | 数据根目录（Raw/Processed/Research 分层存储） | 项目根目录下的 `data/` |
| `QUANT_METADATA_DB` | 元数据 SQLite 数据库路径 | `{QUANT_DATA_ROOT}/metadata.db` 或项目 `data/metadata.db` |
| `QUANT_REPORTS_DIR` | 报告输出目录（HTML 与图表） | 项目根目录下的 `reports/` |

使用方式：复制 `.env.example` 为 `.env`，按需修改；或直接在 shell 中 `export`。部分加载方式依赖 `python-dotenv`（可选）。
