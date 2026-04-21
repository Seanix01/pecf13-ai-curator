"""SQLite-логгер запросов к куратору (адаптирован из PEcf09)."""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


SCHEMA = """
CREATE TABLE IF NOT EXISTS logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    request_id TEXT,
    student_id TEXT,
    student_level TEXT,
    query TEXT NOT NULL,
    response TEXT NOT NULL,
    module_filter TEXT,
    from_cache INTEGER DEFAULT 0,
    response_time_ms INTEGER,
    top_lesson_id TEXT,
    top_distance REAL
)
"""
INDICES = [
    "CREATE INDEX IF NOT EXISTS idx_ts ON logs(timestamp)",
    "CREATE INDEX IF NOT EXISTS idx_student ON logs(student_id)",
    "CREATE INDEX IF NOT EXISTS idx_level ON logs(student_level)",
]


class DatabaseLogger:
    def __init__(self, db_path: str | Path = "/tmp/curator_logs.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(SCHEMA)
            for s in INDICES:
                conn.execute(s)
            conn.commit()

    def log(
        self,
        *,
        query: str,
        response: str,
        request_id: Optional[str] = None,
        student_id: Optional[str] = None,
        student_level: Optional[str] = None,
        module_filter: Optional[str] = None,
        from_cache: bool = False,
        response_time_ms: Optional[int] = None,
        top_lesson_id: Optional[str] = None,
        top_distance: Optional[float] = None,
    ) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT INTO logs (
                    timestamp, request_id, student_id, student_level, query, response,
                    module_filter, from_cache, response_time_ms, top_lesson_id, top_distance
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    datetime.now(timezone.utc).isoformat(),
                    request_id,
                    student_id,
                    student_level,
                    query,
                    response,
                    module_filter,
                    1 if from_cache else 0,
                    response_time_ms,
                    top_lesson_id,
                    top_distance,
                ),
            )
            conn.commit()

    def recent(self, limit: int = 100) -> list[dict[str, Any]]:
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM logs ORDER BY timestamp DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(r) for r in rows]

    def stats(self) -> dict[str, Any]:
        with sqlite3.connect(self.db_path) as conn:
            total = conn.execute("SELECT COUNT(*) FROM logs").fetchone()[0]
            cached = conn.execute("SELECT COUNT(*) FROM logs WHERE from_cache=1").fetchone()[0]
            unique_students = conn.execute(
                "SELECT COUNT(DISTINCT student_id) FROM logs WHERE student_id IS NOT NULL"
            ).fetchone()[0]
            by_level = dict(
                conn.execute(
                    "SELECT student_level, COUNT(*) FROM logs "
                    "WHERE student_level IS NOT NULL GROUP BY student_level"
                ).fetchall()
            )
            by_module = dict(
                conn.execute(
                    "SELECT SUBSTR(top_lesson_id, 1, 4), COUNT(*) FROM logs "
                    "WHERE top_lesson_id IS NOT NULL GROUP BY SUBSTR(top_lesson_id, 1, 4)"
                ).fetchall()
            )
            avg_latency = conn.execute(
                "SELECT AVG(response_time_ms) FROM logs WHERE response_time_ms IS NOT NULL"
            ).fetchone()[0]
            avg_distance = conn.execute(
                "SELECT AVG(top_distance) FROM logs WHERE top_distance IS NOT NULL"
            ).fetchone()[0]
            top_lessons = conn.execute(
                "SELECT top_lesson_id, COUNT(*) as c FROM logs "
                "WHERE top_lesson_id IS NOT NULL GROUP BY top_lesson_id "
                "ORDER BY c DESC LIMIT 10"
            ).fetchall()
        return {
            "total_requests": total,
            "cached_requests": cached,
            "cache_hit_rate_pct": round(cached / total * 100, 1) if total else 0.0,
            "unique_students": unique_students,
            "by_level": by_level,
            "by_module": by_module,
            "avg_response_time_ms": round(avg_latency or 0, 1),
            "avg_retrieval_distance": round(avg_distance or 0, 3),
            "top_lessons": [{"lesson_id": row[0], "count": row[1]} for row in top_lessons],
        }
