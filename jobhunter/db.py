from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    hash TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    location TEXT NOT NULL,
    url TEXT NOT NULL,
    description TEXT,
    posted_at TEXT,
    salary_raw TEXT,
    remote INTEGER DEFAULT 0,
    fetched_at TEXT DEFAULT (datetime('now')),
    score INTEGER,
    verdict TEXT,
    reasons TEXT,
    notified INTEGER DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_jobs_verdict ON jobs(verdict);
CREATE INDEX IF NOT EXISTS idx_jobs_fetched ON jobs(fetched_at);
"""


class Database:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def is_seen(self, job_hash: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM jobs WHERE hash = ?", (job_hash,)
        ).fetchone()
        return row is not None

    def insert_new(self, row: dict) -> bool:
        if self.is_seen(row["hash"]):
            return False
        cols = ",".join(row.keys())
        marks = ",".join("?" for _ in row)
        self.conn.execute(
            f"INSERT INTO jobs ({cols}) VALUES ({marks})", tuple(row.values())
        )
        self.conn.commit()
        return True

    def unscored(self, limit: int) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM jobs WHERE score IS NULL ORDER BY fetched_at DESC LIMIT ?",
            (limit,),
        ).fetchall()

    def record_score(self, job_hash: str, score: int, verdict: str, reasons: list[str]):
        self.conn.execute(
            "UPDATE jobs SET score = ?, verdict = ?, reasons = ? WHERE hash = ?",
            (score, verdict, "\n".join(reasons), job_hash),
        )
        self.conn.commit()

    def pending_digest(self, threshold: int) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM jobs WHERE notified = 0 AND score IS NOT NULL AND score >= ?"
            " ORDER BY score DESC",
            (threshold,),
        ).fetchall()

    def mark_notified(self, job_hash: str):
        self.conn.execute(
            "UPDATE jobs SET notified = 1 WHERE hash = ?", (job_hash,)
        )
        self.conn.commit()

    def close(self):
        self.conn.close()
