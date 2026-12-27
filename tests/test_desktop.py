"""Desktop widget tests: pure formatting + an offscreen UI smoke test.

Run with the conda env:  conda run -n heim python -m pytest tests/test_desktop.py
"""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from desktop.formatting import clamp_percent, format_mb, format_rate, format_uptime


def test_clamp_percent():
    assert clamp_percent(-5) == 0.0
    assert clamp_percent(50) == 50.0
    assert clamp_percent(150) == 100.0
    assert clamp_percent(None) == 0.0


def test_format_uptime():
    assert format_uptime(45) == "45s"
    assert format_uptime(65) == "1m 05s"
    assert format_uptime(3661) == "1h 1m"
    assert format_uptime(90061) == "1d 1h"


def test_format_rate_and_mb():
    assert format_rate(0) == "0 KB/s"
    assert format_rate(512) == "512 KB/s"
    assert format_rate(2048) == "2.0 MB/s"
    assert format_mb(512) == "512 MB"
    assert format_mb(1536) == "1.5 GB"


@pytest.fixture(scope="module")
def qt_app():
    pytest.importorskip("PyQt5.QtWidgets")
    from PyQt5.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    yield app


def test_window_renders_live_data(qt_app, tmp_path):
    from app.database.repository import MetricsRepository
    from app.services.controller import SystemController
    from desktop.theme import STYLESHEET
    from desktop.window import HeimdallWindow
    from desktop.workers import CollectorWorker

    qt_app.setStyleSheet(STYLESHEET)
    repo = MetricsRepository(tmp_path / "test.db")
    worker = CollectorWorker(SystemController(repo), repo)
    window = HeimdallWindow(worker)
    try:
        window._on_system(
            {
                "cpu_total": 25.0,
                "cpu_cores": [10.0, 20.0],
                "cpu_times": {"user": 15.0, "system": 5.0, "idle": 80.0},
                "cpu_count": {"physical": 1, "logical": 2},
                "process_count": 42,
                "ram": {"used_mb": 4096, "total_mb": 8192, "percent": 50.0},
                "swap": {"used_mb": 0, "total_mb": 1024, "percent": 0.0},
                "disk_usage": {"percent": 40.0, "used_gb": 40, "total_gb": 100},
                "disk_io": {"read_kbps": 100.0, "write_kbps": 200.0},
                "net_io": {"up_kbps": 10.0, "down_kbps": 20.0},
            },
            [{"name": "AMD GPU (card0)", "util_percent": 30.0,
              "vram_used_mb": 256, "vram_total_mb": 1024, "temp_c": 55.0}],
        )
        assert window._kpi_cpu_value.text() == "25.0%"
        assert window._kpi_ram_value.text() == "50%"
        assert window._kpi_gpu_value.text() == "30%"
        assert len(window._core_bars) == 2
        assert "Live" in window._live_badge.text()

        window._on_ports([
            {"port": 6006, "protocol": "TCP", "address": "127.0.0.1",
             "pid": 1234, "name": "python", "cmdline": "run.py",
             "cwd": "/tmp", "is_dev_port": True},
            {"port": 631, "protocol": "TCP", "address": "127.0.0.1",
             "pid": None, "name": "unknown (root/protected)",
             "cmdline": "", "cwd": "", "is_dev_port": False},
        ])
        assert window._ports_table.rowCount() == 2
        assert window._ports_table.item(1, 4).text() == "—"  # None PID

        window._port_search.setText("6006")
        assert window._ports_table.rowCount() == 1

        window._on_workloads({
            "apps": [{"pid": 9, "name": "codium", "cmdline": "codium",
                      "ram_mb": 1024, "status": "running"}],
            "conda": [],
            "docker": {"available": False, "containers": []},
            "ollama": {"available": False, "models": []},
        })
        assert window._apps_table.rowCount() == 1
        assert window._docker_summary.text().endswith("Unavailable")
    finally:
        window.close()
        window.deleteLater()
