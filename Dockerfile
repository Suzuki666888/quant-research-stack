# 研究级量化策略平台 - 环境一致性
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir -e . 2>/dev/null || pip install --no-cache-dir -r requirements.txt
COPY src ./src
COPY config ./config
ENV QUANT_DATA_ROOT=/app/data
ENV PYTHONPATH=/app/src

CMD ["python", "-c", "from quant_platform.pipeline import run_pipeline; run_pipeline()"]
