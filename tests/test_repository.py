import sqlite3
from app.database.repository import MetricsRepository


def _sample_snapshot(cpu=25.5):
    return {
        "cpu_total": cpu,
        "ram": {"used_mb": 4096.0, "total_mb": 16384.0, "percent": 25.0},
        "disk_io": {"read_kbps": 120.5, "write_kbps": 45.2},
        "net_io": {"up_kbps": 10.0, "down_kbps": 250.0},
    }


def test_insert_and_get_history(tmp_path):
    repo = MetricsRepository(db_path=tmp_path / "test.db")
    repo.insert_metric(_sample_snapshot(cpu=42.0), gpu_util=15.0, gpu_vram_mb=512.0)

    rows = repo.get_history(minutes=60)
    assert len(rows) == 1
    assert rows[0]["cpu_percent"] == 42.0
    assert rows[0]["gpu_util_percent"] == 15.0
    assert rows[0]["gpu_vram_used_mb"] == 512.0


def test_prune_old_metrics(tmp_path):
    db_file = tmp_path / "test.db"
    repo = MetricsRepository(db_path=db_file)
    repo.insert_metric(_sample_snapshot(cpu=10.0))

    # Manually backdate one row to 48 hours ago
    with sqlite3.connect(db_file) as conn:
        conn.execute(
            """
            INSERT INTO metrics_history (
                recorded_at, cpu_percent, ram_used_mb, ram_percent,
                disk_read_kbps, disk_write_kbps, net_up_kbps, net_down_kbps
            )
            VALUES (datetime('now', '-48 hours'), 99.0, 1000.0, 10.0, 0, 0, 0, 0)
            """
        )

    deleted = repo.prune_old_metrics(hours=24)
    assert deleted == 1
    assert len(repo.get_history(minutes=1440)) == 1


def test_log_action(tmp_path):
    db_file = tmp_path / "test.db"
    repo = MetricsRepository(db_path=db_file)
    repo.log_action("port", "8080", "kill", "success", "Terminated test process")

    with sqlite3.connect(db_file) as conn:
        row = conn.execute(
            "SELECT target_type, target_id, action, status FROM action_logs"
        ).fetchone()

    assert row == ("port", "8080", "kill", "success")