import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "heimdall.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


class MetricsRepository:
    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH):
        self.db_path = Path(db_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def _init_db(self) -> None:
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        with self._connect() as conn:
            conn.executescript(schema)

    def insert_metric(self, snapshot: dict, gpu_util: float | None = None, gpu_vram_mb: float | None = None) -> None:
        query = """
            INSERT INTO metrics_history (
                cpu_percent, ram_used_mb, ram_percent,
                gpu_util_percent, gpu_vram_used_mb,
                disk_read_kbps, disk_write_kbps,
                net_up_kbps, net_down_kbps
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params = (
            snapshot["cpu_total"],
            snapshot["ram"]["used_mb"],
            snapshot["ram"]["percent"],
            gpu_util,
            gpu_vram_mb,
            snapshot["disk_io"]["read_kbps"],
            snapshot["disk_io"]["write_kbps"],
            snapshot["net_io"]["up_kbps"],
            snapshot["net_io"]["down_kbps"],
        )
        with self._connect() as conn:
            conn.execute(query, params)

    def get_history(self, minutes: int = 60) -> list[dict]:
        minutes = max(1, min(minutes, 1440))
        query = """
            SELECT
                recorded_at, cpu_percent, ram_used_mb, ram_percent,
                gpu_util_percent, gpu_vram_used_mb,
                disk_read_kbps, disk_write_kbps,
                net_up_kbps, net_down_kbps
            FROM metrics_history
            WHERE recorded_at >= datetime('now', ?)
            ORDER BY recorded_at ASC
        """
        with self._connect() as conn:
            rows = conn.execute(query, (f"-{minutes} minutes",)).fetchall()
        return [dict(row) for row in rows]

    def prune_old_metrics(self, hours: int = 24) -> int:
        query = "DELETE FROM metrics_history WHERE recorded_at < datetime('now', ?)"
        with self._connect() as conn:
            cursor = conn.execute(query, (f"-{hours} hours",))
            return cursor.rowcount

    def log_action(
        self,
        target_type: str,
        target_id: str,
        action: str,
        status: str,
        details: str | None = None,
    ) -> None:
        query = """
            INSERT INTO action_logs (target_type, target_id, action, status, details)
            VALUES (?, ?, ?, ?, ?)
        """
        with self._connect() as conn:
            conn.execute(query, (target_type, str(target_id), action, status, details))