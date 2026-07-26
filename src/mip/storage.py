"""SQLite storage, run provenance, and deterministic exports."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import UTC, datetime
import json
from pathlib import Path
import sqlite3
from typing import Any, Iterator
from uuid import uuid4

from mip.models import EvidenceItem


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS ingestion_runs (
    run_id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    search_query TEXT NOT NULL,
    requested_limit INTEGER NOT NULL CHECK(requested_limit > 0),
    status TEXT NOT NULL CHECK(status IN ('running', 'succeeded', 'failed')),
    received_count INTEGER NOT NULL DEFAULT 0,
    persisted_count INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    started_at TEXT NOT NULL,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS evidence_items (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    source_id TEXT,
    url TEXT NOT NULL,
    evidence_type TEXT NOT NULL,
    title TEXT,
    text TEXT NOT NULL,
    author TEXT,
    score REAL,
    created_at TEXT,
    retrieved_at TEXT NOT NULL,
    search_query TEXT NOT NULL,
    metadata_json TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS evidence_source_idx ON evidence_items(source);
CREATE INDEX IF NOT EXISTS evidence_query_idx ON evidence_items(search_query);
CREATE INDEX IF NOT EXISTS evidence_type_idx ON evidence_items(evidence_type);
CREATE UNIQUE INDEX IF NOT EXISTS evidence_url_type_idx
ON evidence_items(url, evidence_type);
"""


def now() -> str:
    return datetime.now(UTC).isoformat()


class EvidenceRepository:
    def __init__(self, database_path: Path):
        self.database_path = database_path
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.database_path, timeout=5)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def start_run(self, source: str, query: str, limit: int) -> str:
        run_id = uuid4().hex
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO ingestion_runs(
                    run_id, source, search_query, requested_limit, status, started_at
                ) VALUES (?, ?, ?, ?, 'running', ?)
                """,
                (run_id, source, query, limit, now()),
            )
        return run_id

    def finish_run(
        self,
        run_id: str,
        *,
        received_count: int,
        persisted_count: int,
        error: str | None = None,
    ) -> None:
        status = "failed" if error else "succeeded"
        with self._connect() as connection:
            cursor = connection.execute(
                """
                UPDATE ingestion_runs
                SET status = ?, received_count = ?, persisted_count = ?,
                    error = ?, completed_at = ?
                WHERE run_id = ? AND status = 'running'
                """,
                (status, received_count, persisted_count, error, now(), run_id),
            )
            if cursor.rowcount != 1:
                raise RuntimeError(f"unknown or closed ingestion run: {run_id}")

    def upsert_many(self, items: list[EvidenceItem]) -> int:
        sql = """
        INSERT INTO evidence_items (
            id, source, source_id, url, evidence_type, title, text, author,
            score, created_at, retrieved_at, search_query, metadata_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            title = excluded.title,
            text = excluded.text,
            author = excluded.author,
            score = excluded.score,
            created_at = excluded.created_at,
            retrieved_at = excluded.retrieved_at,
            search_query = excluded.search_query,
            metadata_json = excluded.metadata_json
        """
        rows = [
            (
                item.id,
                item.source,
                item.source_id,
                str(item.url),
                item.evidence_type,
                item.title,
                item.text,
                item.author,
                item.score,
                item.created_at.isoformat() if item.created_at else None,
                item.retrieved_at.isoformat(),
                item.search_query,
                json.dumps(item.metadata, ensure_ascii=False, sort_keys=True),
            )
            for item in items
        ]
        with self._connect() as connection:
            connection.executemany(sql, rows)
        return len(rows)

    def all(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT * FROM evidence_items
                ORDER BY retrieved_at DESC, id ASC
                """
            ).fetchall()
        output: list[dict[str, Any]] = []
        for row in rows:
            item = dict(row)
            item["metadata"] = json.loads(item.pop("metadata_json"))
            output.append(item)
        return output

    def runs(self) -> list[dict[str, Any]]:
        with self._connect() as connection:
            return [
                dict(row)
                for row in connection.execute(
                    "SELECT * FROM ingestion_runs ORDER BY started_at DESC"
                )
            ]

    def stats(self) -> dict[str, Any]:
        with self._connect() as connection:
            total = connection.execute(
                "SELECT COUNT(*) AS count FROM evidence_items"
            ).fetchone()["count"]
            by_source = {
                row["source"]: row["count"]
                for row in connection.execute(
                    """
                    SELECT source, COUNT(*) AS count
                    FROM evidence_items
                    GROUP BY source
                    ORDER BY source
                    """
                )
            }
            failed_runs = connection.execute(
                "SELECT COUNT(*) AS count FROM ingestion_runs WHERE status = 'failed'"
            ).fetchone()["count"]
        return {
            "evidence_items": total,
            "by_source": by_source,
            "failed_runs": failed_runs,
        }
