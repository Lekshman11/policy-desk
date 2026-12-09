"""SQLite database connections, transactions, and idempotent migrations."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

MIGRATIONS = Path(__file__).parent / "migrations"


class Database:
    def __init__(self, path: str):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 10000")
        return conn

    @contextmanager
    def session(self, write: bool = False) -> Iterator[sqlite3.Connection]:
        """Run one short transaction: commit on success, roll back on any failure."""
        conn = self._connect()
        try:
            # BEGIN IMMEDIATE acquires the write lock upfront to avoid writer deadlocks.
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield conn
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    def migrate(self) -> list[str]:
        """Apply pending .sql migration scripts in sorted order. Safe to run repeatedly."""
        conn = self._connect()
        applied: list[str] = []
        try:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.execute("CREATE TABLE IF NOT EXISTS schema_version (name TEXT PRIMARY KEY)")
            done = {row["name"] for row in conn.execute("SELECT name FROM schema_version")}
            for script in sorted(MIGRATIONS.glob("*.sql")):
                if script.name in done:
                    continue
                sql = script.read_text(encoding="utf-8")
                conn.executescript(
                    f"BEGIN;\n{sql}\n"
                    f"INSERT INTO schema_version VALUES ('{script.name}');\nCOMMIT;"
                )
                applied.append(script.name)
            return applied
        finally:
            conn.close()
