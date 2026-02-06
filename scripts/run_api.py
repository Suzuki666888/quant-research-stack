#!/usr/bin/env python3
"""启动 API 服务：uvicorn quant_platform.api.app:app"""
import sys
from pathlib import Path

# 将 src 加入 path
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "quant_platform.api.app:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
    )
