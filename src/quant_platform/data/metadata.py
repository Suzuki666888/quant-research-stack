"""
数据版本与实验元数据存储
使用 SQLite 最小化起步；可切换为 PostgreSQL。
记录：数据版本、覆盖区间、实验 run（data_version, code_commit, config_snapshot）。
"""
import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "metadata.db"


def _get_db_path() -> Path:
    return Path(os.environ.get("QUANT_METADATA_DB", DEFAULT_DB_PATH))


def _ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS data_versions (
            version TEXT PRIMARY KEY,
            layer TEXT NOT NULL,
            source_version TEXT,
            script_version TEXT,
            date_start TEXT,
            date_end TEXT,
            assets TEXT,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS experiments (
            experiment_id TEXT PRIMARY KEY,
            data_version TEXT,
            code_commit TEXT,
            config_snapshot TEXT,
            summary_metrics TEXT,
            created_at TEXT NOT NULL
        );
    """)
    # 兼容旧表：若无 summary_metrics 则添加
    cur = conn.execute("PRAGMA table_info(experiments)")
    cols = [r[1] for r in cur.fetchall()]
    if "summary_metrics" not in cols:
        conn.execute("ALTER TABLE experiments ADD COLUMN summary_metrics TEXT")


class MetadataStore:
    """元数据存储：数据版本与实验记录。"""

    def __init__(self, db_path: Optional[Path] = None) -> None:
        self.db_path = Path(db_path or _get_db_path())
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path))
        _ensure_schema(conn)
        conn.close()

    def _conn(self) -> sqlite3.Connection:
        return sqlite3.connect(str(self.db_path))

    def register_data_version(
        self,
        version: str,
        layer: str,
        *,
        source_version: Optional[str] = None,
        script_version: Optional[str] = None,
        date_start: Optional[str] = None,
        date_end: Optional[str] = None,
        assets: Optional[list[str]] = None,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        with self._conn() as c:
            c.execute(
                """INSERT OR REPLACE INTO data_versions
                   (version, layer, source_version, script_version, date_start, date_end, assets, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    version,
                    layer,
                    source_version,
                    script_version,
                    date_start,
                    date_end,
                    json.dumps(assets) if assets else None,
                    now,
                ),
            )

    def record_experiment(
        self,
        experiment_id: str,
        *,
        data_version: Optional[str] = None,
        code_commit: Optional[str] = None,
        config_snapshot: Any = None,
        summary_metrics: Any = None,
    ) -> str:
        now = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        config_str = json.dumps(config_snapshot) if config_snapshot is not None else None
        metrics_str = json.dumps(summary_metrics) if summary_metrics is not None else None
        with self._conn() as c:
            cur = c.execute("PRAGMA table_info(experiments)")
            cols = [r[1] for r in cur.fetchall()]
            if "summary_metrics" in cols:
                c.execute(
                    """INSERT OR REPLACE INTO experiments
                       (experiment_id, data_version, code_commit, config_snapshot, summary_metrics, created_at)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (experiment_id, data_version, code_commit, config_str, metrics_str, now),
                )
            else:
                c.execute(
                    """INSERT OR REPLACE INTO experiments
                       (experiment_id, data_version, code_commit, config_snapshot, created_at)
                       VALUES (?, ?, ?, ?, ?)""",
                    (experiment_id, data_version, code_commit, config_str, now),
                )
        return experiment_id

    def get_experiment(self, experiment_id: str) -> Optional[dict]:
        with self._conn() as c:
            cur = c.execute("PRAGMA table_info(experiments)")
            cols = [r[1] for r in cur.fetchall()]
            if "summary_metrics" in cols:
                row = c.execute(
                    "SELECT experiment_id, data_version, code_commit, config_snapshot, summary_metrics, created_at FROM experiments WHERE experiment_id = ?",
                    (experiment_id,),
                ).fetchone()
                if not row:
                    return None
                return {
                    "experiment_id": row[0],
                    "data_version": row[1],
                    "code_commit": row[2],
                    "config_snapshot": json.loads(row[3]) if row[3] else None,
                    "summary_metrics": json.loads(row[4]) if row[4] else None,
                    "created_at": row[5],
                }
            row = c.execute(
                "SELECT experiment_id, data_version, code_commit, config_snapshot, created_at FROM experiments WHERE experiment_id = ?",
                (experiment_id,),
            ).fetchone()
        if not row:
            return None
        return {
            "experiment_id": row[0],
            "data_version": row[1],
            "code_commit": row[2],
            "config_snapshot": json.loads(row[3]) if row[3] else None,
            "summary_metrics": None,
            "created_at": row[4],
        }

    def list_experiments(self, limit: int = 50) -> list[dict]:
        """按创建时间倒序返回实验列表。"""
        with self._conn() as c:
            cur = c.execute("PRAGMA table_info(experiments)")
            cols = [r[1] for r in cur.fetchall()]
            if "summary_metrics" in cols:
                rows = c.execute(
                    "SELECT experiment_id, data_version, code_commit, config_snapshot, summary_metrics, created_at FROM experiments ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
                return [
                    {
                        "experiment_id": r[0],
                        "data_version": r[1],
                        "code_commit": r[2],
                        "config_snapshot": json.loads(r[3]) if r[3] else None,
                        "summary_metrics": json.loads(r[4]) if r[4] else None,
                        "created_at": r[5],
                    }
                    for r in rows
                ]
            rows = c.execute(
                "SELECT experiment_id, data_version, code_commit, config_snapshot, created_at FROM experiments ORDER BY created_at DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [
            {
                "experiment_id": r[0],
                "data_version": r[1],
                "code_commit": r[2],
                "config_snapshot": json.loads(r[3]) if r[3] else None,
                "summary_metrics": None,
                "created_at": r[4],
            }
            for r in rows
        ]


_store: Optional[MetadataStore] = None


def get_metadata_store(db_path: Optional[Path] = None) -> MetadataStore:
    global _store
    if _store is None:
        _store = MetadataStore(db_path)
    return _store
