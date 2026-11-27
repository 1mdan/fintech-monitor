import sqlite3
from pathlib import Path

DB_PATH = Path("data/monitor.db")


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as c:
        c.execute(
            """
            CREATE TABLE IF NOT EXISTS probes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                target TEXT NOT NULL,
                ts DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                status_code INTEGER,
                latency_ms REAL NOT NULL,
                ok INTEGER NOT NULL,
                schema_ok INTEGER,
                usd_buy REAL,
                usd_sell REAL,
                error TEXT
            )
            """
        )
        c.execute("CREATE INDEX IF NOT EXISTS idx_probes_target_ts ON probes(target, ts)")


def save_probe(r: dict) -> None:
    with get_conn() as c:
        c.execute(
            """
            INSERT INTO probes
            (target, status_code, latency_ms, ok, schema_ok, usd_buy, usd_sell, error)
            VALUES (:target, :status_code, :latency_ms, :ok, :schema_ok, :usd_buy, :usd_sell, :error)
            """,
            r,
        )


def fetch_probes(target: str, hours: int) -> list[sqlite3.Row]:
    with get_conn() as c:
        return c.execute(
            """
            SELECT * FROM probes
            WHERE target = ? AND ts >= datetime('now', ?)
            ORDER BY ts
            """,
            (target, f"-{hours} hours"),
        ).fetchall()