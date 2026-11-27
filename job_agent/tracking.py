from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class JobTracker:
    """Local SQLite history of evaluated jobs and application outcomes."""

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._connection = sqlite3.connect(path)
        self._connection.execute(
            """
            CREATE TABLE IF NOT EXISTS job_runs (
                id INTEGER PRIMARY KEY,
                job_id TEXT NOT NULL,
                run_id TEXT NOT NULL,
                title TEXT NOT NULL DEFAULT '',
                company TEXT NOT NULL DEFAULT '',
                location TEXT NOT NULL DEFAULT '',
                url TEXT NOT NULL DEFAULT '',
                match_percent REAL,
                recommendation TEXT NOT NULL DEFAULT '',
                ats_score REAL,
                status TEXT NOT NULL,
                cv_path TEXT NOT NULL DEFAULT '',
                payload_json TEXT NOT NULL,
                processed_at TEXT NOT NULL
            )
            """
        )
        self._connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_job_runs_job_id ON job_runs(job_id)"
        )
        self._connection.commit()

    def record(self, run_id: str, record: dict) -> None:
        self._connection.execute(
            """
            INSERT INTO job_runs (
                job_id, run_id, title, company, location, url, match_percent,
                recommendation, ats_score, status, cv_path, payload_json, processed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(record.get("job_id", "")),
                run_id,
                record.get("title", ""),
                record.get("company", ""),
                record.get("location", ""),
                record.get("url", ""),
                record.get("match_percent"),
                record.get("recommendation", ""),
                record.get("ats_score"),
                record.get("status", "error"),
                record.get("cv_path", ""),
                json.dumps(record, ensure_ascii=False),
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        self._connection.commit()

    def history(self, limit: int = 20, status: str | None = None) -> list[dict]:
        if limit < 1:
            raise ValueError("History limit must be at least 1.")
        query = """
            SELECT processed_at, title, company, location, match_percent,
                   recommendation, ats_score, status, url, cv_path
            FROM job_runs
        """
        params: list[object] = []
        if status:
            query += " WHERE status = ?"
            params.append(status)
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        rows = self._connection.execute(query, params).fetchall()
        columns = (
            "processed_at",
            "title",
            "company",
            "location",
            "match_percent",
            "recommendation",
            "ats_score",
            "status",
            "url",
            "cv_path",
        )
        return [dict(zip(columns, row)) for row in rows]

    def close(self) -> None:
        self._connection.close()
