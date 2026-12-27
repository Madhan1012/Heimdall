"""HeimdallWindow — native PyQt5 recreation of the HTML dashboard pages.

Pages: Resources (system_resources.html), Workloads (active_workload.html),
Ports (local_network_ports.html). Supporting-states patterns (confirm
sheets, unavailable-daemon cards) are reused as QMessageBox confirms and
empty-state cards.
"""

from __future__ import annotations

import platform
import socket
import time
from collections import deque

import psutil
from PyQt5.QtCore import QMetaObject, Q_ARG, Qt, QTimer
from PyQt5.QtGui import QColor, QIcon, QPixmap
from PyQt5.QtWidgets import (
    QButtonGroup,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QStatusBar,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from desktop.formatting import format_mb, format_rate, format_uptime
from desktop.theme import COLORS
from desktop.widgets import LineChart, MeterBar

RING_SIZE = 300  # 5 min at 1s ticks


def _card() -> QFrame:
    frame = QFrame()
    frame.setObjectName("card")
    return frame


def _label(text: str, object_name: str = "", parent=None) -> QLabel:
    label = QLabel(text, parent)
    if object_name:
        label.setObjectName(object_name)
    return label


def _table(headers: list[str]) -> QTableWidget:
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QTableWidget.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectRows)
    table.setAlternatingRowColors(True)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(44)
    header = table.horizontalHeader()
    header.setStretchLastSection(False)
    header.setSectionResizeMode(QHeaderView.Stretch)
    header.setSectionResizeMode(len(headers) - 1, QHeaderView.Interactive)
    header.setMinimumSectionSize(50)
    table.setColumnWidth(len(headers) - 1, 120)
    return table


def _stretch_column(table: QTableWidget, column: int) -> None:
    """Make one column absorb surplus width (QTableWidget has no setColumnStretch)."""
    table.horizontalHeader().setSectionResizeMode(column, QHeaderView.Stretch)


def _stat_box(label_text: str) -> tuple[QWidget, QLabel]:
    box = QWidget()
    layout = QVBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(2)
    layout.addWidget(_label(label_text.upper(), "statLabel"))
    value = _label("—", "statValue")
    layout.addWidget(value)
    return box, value


def _action_btn(text: str, object_name: str) -> QPushButton:
    btn = QPushButton(text)
    btn.setObjectName(object_name)
    btn.setCursor(Qt.PointingHandCursor)
    btn.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
    return btn


class HeimdallWindow(QMainWindow):
    def __init__(self, worker, refresh_seconds: int = 1, parent=None):
        super().__init__(parent)
        self._worker = worker
        self._paused = False
        self._quit = False
        self._tray_notice_shown = False
        self._pending = {"system": False, "workloads": False, "ports": False, "history": False}
        self._last_system_ok = 0.0
        self._ports_data: list[dict] = []
        self._workloads_data: dict = {}
        self._disk_peak = 1.0
        self._net_peak = 1.0

        self._ring_cpu: deque = deque(maxlen=RING_SIZE)
        self._ring_user: deque = deque(maxlen=RING_SIZE)
        self._ring_sys: deque = deque(maxlen=RING_SIZE)
        self._ring_ram: deque = deque(maxlen=RING_SIZE)
        self._ring_gpu: deque = deque(maxlen=RING_SIZE)
        self._ring_down: deque = deque(maxlen=RING_SIZE)
        self._ring_up: deque = deque(maxlen=RING_SIZE)

        self.setWindowTitle("Heimdall")
        self.resize(1180, 760)
        self.setMinimumSize(760, 540)

        self._build_ui()
        self._connect_worker()
        self._setup_tray()
        self._start_timers(refresh_seconds)

        # Initial polls.
        self._request("history")
        self._request("system")
        self._request("workloads")
        self._request("ports")

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.setCentralWidget(root)

        outer.addWidget(self._build_header())

        self._pages = QStackedWidget()
        self._pages.addWidget(self._build_resources_page())
        self._pages.addWidget(self._build_workloads_page())
        self._pages.addWidget(self._build_ports_page())
        outer.addWidget(self._pages, 1)

        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage(
            "Local only · 127.0.0.1 — nothing leaves your machine."
        )

    def _build_header(self) -> QFrame:
        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(56)
        row = QHBoxLayout(header)
        row.setContentsMargins(16, 8, 16, 8)
        row.setSpacing(12)

        logo = _label("H", "logo")
        logo.setFixedSize(26, 26)
        logo.setAlignment(Qt.AlignCenter)
        row.addWidget(logo)
        row.addWidget(_label("Heimdall", "appTitle"))

        self._host_pill = _label(socket.gethostname(), "pill")
        row.addWidget(self._host_pill)
        self._kernel_label = _label(platform.release(), "muted")
        row.addWidget(self._kernel_label)
        self._uptime_label = _label("up —", "muted")
        row.addWidget(self._uptime_label)

        row.addStretch(1)

        nav = QFrame()
        nav.setStyleSheet(
            "background:#F2F2F7;border:1px solid rgba(210,210,215,0.6);"
            "border-radius:8px;"
        )
        nav_row = QHBoxLayout(nav)
        nav_row.setContentsMargins(3, 3, 3, 3)
        nav_row.setSpacing(2)
        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        self._nav_buttons = []
        for idx, name in enumerate(["Resources", "Workloads", "Ports"]):
            btn = QPushButton(name)
            btn.setObjectName("navBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _checked=False, i=idx: self._show_page(i))
            self._nav_group.addButton(btn, idx)
            nav_row.addWidget(btn)
            self._nav_buttons.append(btn)
        self._nav_buttons[0].setChecked(True)
        row.addWidget(nav)

        self._pause_btn = QPushButton("Pause")
        self._pause_btn.setObjectName("ghostBtn")
        self._pause_btn.setCheckable(True)
        self._pause_btn.clicked.connect(self._toggle_pause)
        row.addWidget(self._pause_btn)

        self._live_badge = _label("● Live", "liveBadge")
        row.addWidget(self._live_badge)
        return header

    def _show_page(self, index: int) -> None:
        self._pages.setCurrentIndex(index)
        if index == 1:
            self._request("workloads")
        elif index == 2:
            self._request("ports")

    def _toggle_pause(self) -> None:
        self._paused = self._pause_btn.isChecked()
        self._pause_btn.setText("Resume" if self._paused else "Pause")
        self._set_live(stale=self._paused, text="Paused" if self._paused else "● Live")

    def _set_live(self, stale: bool, text: str | None = None) -> None:
        self._live_badge.setProperty("stale", stale)
        self._live_badge.style().unpolish(self._live_badge)
        self._live_badge.style().polish(self._live_badge)
        if text is not None:
            self._live_badge.setText(text)

    # ------------------------------------------------------------- Resources
    def _build_resources_page(self) -> QScrollArea:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        kpis = QGridLayout()
        kpis.setSpacing(12)
        for col in range(4):
            kpis.setColumnStretch(col, 1)
        layout.addLayout(kpis)

        # CPU KPI
        cpu_card = _card()
        c = QVBoxLayout(cpu_card)
        c.setContentsMargins(16, 12, 16, 12)
        c.addWidget(_label("CPU", "kpiLabel"))
        self._kpi_cpu_value = _label("—", "kpiValue")
        c.addWidget(self._kpi_cpu_value)
        self._kpi_cpu_sub = _label("…", "kpiSub")
        c.addWidget(self._kpi_cpu_sub)
        self._kpi_cpu_spark = LineChart(y_max=100.0)
        self._kpi_cpu_spark.setMinimumHeight(44)
        c.addWidget(self._kpi_cpu_spark)
        kpis.addWidget(cpu_card, 0, 0)

        # RAM KPI
        ram_card = _card()
        c = QVBoxLayout(ram_card)
        c.setContentsMargins(16, 12, 16, 12)
        c.addWidget(_label("Memory", "kpiLabel"))
        self._kpi_ram_value = _label("—", "kpiValue")
        c.addWidget(self._kpi_ram_value)
        self._kpi_ram_sub = _label("…", "kpiSub")
        c.addWidget(self._kpi_ram_sub)
        self._kpi_ram_bar = MeterBar(COLORS["green"])
        c.addWidget(self._kpi_ram_bar)
        kpis.addWidget(ram_card, 0, 1)

        # GPU KPI
        gpu_card = _card()
        c = QVBoxLayout(gpu_card)
        c.setContentsMargins(16, 12, 16, 12)
        c.addWidget(_label("GPU · Accelerator", "kpiLabel"))
        self._kpi_gpu_value = _label("—", "kpiValue")
        c.addWidget(self._kpi_gpu_value)
        self._kpi_gpu_sub = _label("…", "kpiSub")
        c.addWidget(self._kpi_gpu_sub)
        self._kpi_gpu_bar = MeterBar(COLORS["purple"])
        c.addWidget(self._kpi_gpu_bar)
        kpis.addWidget(gpu_card, 0, 2)

        # Network KPI
        net_card = _card()
        c = QVBoxLayout(net_card)
        c.setContentsMargins(16, 12, 16, 12)
        c.addWidget(_label("Network", "kpiLabel"))
        self._kpi_net_value = _label("—", "kpiValue")
        c.addWidget(self._kpi_net_value)
        self._kpi_net_sub = _label("…", "kpiSub")
        c.addWidget(self._kpi_net_sub)
        self._kpi_net_spark = LineChart(y_max=None)
        self._kpi_net_spark.setMinimumHeight(44)
        c.addWidget(self._kpi_net_spark)
        kpis.addWidget(net_card, 0, 3)

        # CPU panel
        cpu_panel = _card()
        cl = QVBoxLayout(cpu_panel)
        cl.setContentsMargins(20, 16, 20, 16)
        cl.setSpacing(12)
        cl.addWidget(_label("CPU Cores — Activity Monitor", "cardTitle"))
        self._cpu_chart = LineChart(y_max=100.0)
        self._cpu_chart.setMinimumHeight(150)
        cl.addWidget(self._cpu_chart)
        stats_row = QHBoxLayout()
        self._cpu_stats: dict[str, QLabel] = {}
        for key, title in [
            ("total", "Total"), ("user", "User"), ("system", "System"),
            ("idle", "Idle"), ("procs", "Processes"), ("swap", "Swap"),
        ]:
            box, value = _stat_box(title)
            self._cpu_stats[key] = value
            stats_row.addWidget(box)
            stats_row.addStretch(1)
        cl.addLayout(stats_row)
        self._core_grid = QGridLayout()
        self._core_grid.setSpacing(6)
        cl.addLayout(self._core_grid)
        self._core_bars: list[MeterBar] = []
        layout.addWidget(cpu_panel)

        # Disk & network panel
        io_panel = _card()
        il = QVBoxLayout(io_panel)
        il.setContentsMargins(20, 16, 20, 16)
        il.setSpacing(12)
        il.addWidget(_label("Disk & Network I/O", "cardTitle"))
        io_row = QHBoxLayout()
        io_row.setSpacing(24)
        self._disk_stats: dict[str, QLabel] = {}
        disk_box = QWidget()
        dl = QVBoxLayout(disk_box)
        dl.setContentsMargins(0, 0, 0, 0)
        dl.setSpacing(6)
        dl.addWidget(_label("Disk / usage", "statLabel"))
        self._disk_usage_value = _label("—", "statValue")
        dl.addWidget(self._disk_usage_value)
        self._disk_bar = MeterBar(COLORS["blue"])
        dl.addWidget(self._disk_bar)
        io_row.addWidget(disk_box, 2)
        for key, title in [
            ("read", "Read"), ("write", "Write"), ("down", "Download"), ("up", "Upload"),
        ]:
            box, value = _stat_box(title)
            self._disk_stats[key] = value
            io_row.addWidget(box, 1)
        il.addLayout(io_row)
        layout.addWidget(io_panel)

        # History panel
        hist_panel = _card()
        hl = QVBoxLayout(hist_panel)
        hl.setContentsMargins(20, 16, 20, 16)
        hl.setSpacing(12)
        hl.addWidget(_label("Resource History (last 60m)", "cardTitle"))
        self._history_chart = LineChart(y_max=100.0)
        self._history_chart.setMinimumHeight(130)
        hl.addWidget(self._history_chart)
        self._history_stats = _label("Waiting for history…", "muted")
        self._history_stats.setWordWrap(True)
        hl.addWidget(self._history_stats)
        layout.addWidget(hist_panel)

        layout.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(page)
        return scroll

    # ------------------------------------------------------------- Workloads
    def _build_workloads_page(self) -> QScrollArea:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        def section(title: str) -> tuple[QLabel, QVBoxLayout]:
            row = QHBoxLayout()
            row.addWidget(_label(title.upper(), "sectionTitle"))
            summary = _label("", "muted")
            row.addWidget(summary)
            row.addStretch(1)
            layout.addLayout(row)
            box = QVBoxLayout()
            layout.addLayout(box)
            return summary, box

        self._ollama_summary, self._ollama_box = section("Local AI Models (Ollama)")
        self._docker_summary, self._docker_box = section("Docker Containers")
        self._conda_summary, self._conda_box = section("Active Conda Environments")
        self._conda_table = _table(["Process", "Status", "PID", "RAM", ""])
        _stretch_column(self._conda_table, 0)
        self._conda_table.setFixedHeight(260)
        self._conda_box.addWidget(self._conda_table)
        self._apps_summary, self._apps_box = section("User Applications (UID >= 1000)")
        self._apps_table = _table(["Process", "Status", "PID", "RAM", ""])
        _stretch_column(self._apps_table, 0)
        self._apps_table.setFixedHeight(340)
        self._apps_box.addWidget(self._apps_table)
        layout.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setWidget(page)
        return scroll

    # ----------------------------------------------------------------- Ports
    def _build_ports_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        header_row = QHBoxLayout()
        header_row.addWidget(_label("LISTENING PORTS (SS -TULNP)", "sectionTitle"))
        self._ports_count = _label("", "pill")
        header_row.addWidget(self._ports_count)
        header_row.addStretch(1)
        self._port_search = QLineEdit()
        self._port_search.setObjectName("search")
        self._port_search.setPlaceholderText("Filter by port, process, PID…")
        self._port_search.setMinimumWidth(260)
        self._port_search.textChanged.connect(self._render_ports)
        header_row.addWidget(self._port_search)
        refresh = QPushButton("Refresh")
        refresh.setObjectName("ghostBtn")
        refresh.clicked.connect(lambda: self._request("ports", force=True))
        header_row.addWidget(refresh)
        layout.addLayout(header_row)

        self._ports_table = _table(
            ["Port", "Protocol", "Address", "Process", "PID", "", ""]
        )
        _stretch_column(self._ports_table, 3)
        layout.addWidget(self._ports_table, 1)
        return page

    # ------------------------------------------------------------- plumbing
    def _connect_worker(self) -> None:
        w = self._worker
        w.system_ready.connect(self._on_system)
        w.workloads_ready.connect(self._on_workloads)
        w.ports_ready.connect(self._on_ports)
        w.history_ready.connect(self._on_history)
        w.action_done.connect(self._on_action_done)
        w.failed.connect(self._on_failed)

    def _start_timers(self, refresh_seconds: int) -> None:
        self._sys_timer = QTimer(self)
        self._sys_timer.timeout.connect(
            lambda: None if self._paused else self._request("system")
        )
        self._sys_timer.start(max(1, int(refresh_seconds)) * 1000)

        self._slow_timer = QTimer(self)
        self._slow_timer.timeout.connect(self._slow_tick)
        self._slow_timer.start(5000)

        self._history_timer = QTimer(self)
        self._history_timer.timeout.connect(lambda: self._request("history"))
        self._history_timer.start(60_000)

        self._watchdog = QTimer(self)
        self._watchdog.timeout.connect(self._check_live)
        self._watchdog.start(1000)

    def _slow_tick(self) -> None:
        if self._paused:
            return
        self._request("workloads")
        self._request("ports")

    def _check_live(self) -> None:
        if self._paused:
            return
        if self._last_system_ok and (time.monotonic() - self._last_system_ok) > 4:
            self._set_live(stale=True, text="Reconnecting…")

    def _setup_tray(self) -> None:
        from PyQt5.QtWidgets import QMenu, QSystemTrayIcon

        self._tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.transparent)
        from PyQt5.QtGui import QFont, QPainter

        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QColor(COLORS["primary"]))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(2, 2, 60, 60, 14, 14)
        painter.setPen(QColor("#FFFFFF"))
        font = QFont("Inter", 32)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignCenter, "H")
        painter.end()

        self._tray = QSystemTrayIcon(QIcon(pixmap), self)
        self._tray.setToolTip("Heimdall")
        menu = QMenu()
        show_action = menu.addAction("Show Heimdall")
        show_action.triggered.connect(self._show_from_tray)
        menu.addSeparator()
        quit_action = menu.addAction("Quit")
        quit_action.triggered.connect(self._quit_app)
        self._tray.setContextMenu(menu)
        self._tray.activated.connect(
            lambda reason: self._show_from_tray()
            if reason == QSystemTrayIcon.DoubleClick
            else None
        )
        self._tray.show()

    def _show_from_tray(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _quit_app(self) -> None:
        self._quit = True
        if self._tray is not None:
            self._tray.hide()
        from PyQt5.QtWidgets import QApplication

        QApplication.instance().quit()

    def closeEvent(self, event) -> None:  # noqa: N802
        if self._tray is not None and not self._quit:
            self.hide()
            event.ignore()
            if not self._tray_notice_shown:
                self._tray_notice_shown = True
                self._tray.showMessage(
                    "Heimdall is still running",
                    "Double-click the tray icon to reopen. Use Quit in the tray menu to exit.",
                    QIcon(),
                    3000,
                )
            return
        super().closeEvent(event)

    # -------------------------------------------------------------- requests
    def _request(self, task: str, force: bool = False) -> None:
        if self._pending.get(task) and not force:
            return
        self._pending[task] = True
        signal = {
            "system": self._worker.request_system,
            "workloads": self._worker.request_workloads,
            "ports": self._worker.request_ports,
            "history": self._worker.request_history,
        }[task]
        signal.emit()

    # --------------------------------------------------------------- results
    def _on_system(self, snapshot: dict, gpus: list) -> None:
        self._pending["system"] = False
        self._last_system_ok = time.monotonic()
        if not self._paused:
            self._set_live(stale=False, text="● Live")

        cpu_total = float(snapshot.get("cpu_total") or 0)
        times = snapshot.get("cpu_times") or {}
        ram = snapshot.get("ram") or {}
        gpu = gpus[0] if gpus else None
        net = snapshot.get("net_io") or {}
        disk_io = snapshot.get("disk_io") or {}

        self._ring_cpu.append(cpu_total)
        self._ring_user.append(float(times.get("user") or 0))
        self._ring_sys.append(float(times.get("system") or 0))
        self._ring_ram.append(float(ram.get("percent") or 0))
        self._ring_gpu.append(float(gpu["util_percent"]) if gpu else 0.0)
        self._ring_down.append(float(net.get("down_kbps") or 0))
        self._ring_up.append(float(net.get("up_kbps") or 0))

        counts = snapshot.get("cpu_count") or {}
        self._kpi_cpu_value.setText(f"{cpu_total:.1f}%")
        self._kpi_cpu_sub.setText(
            f"{counts.get('logical', len(snapshot.get('cpu_cores') or []))} logical cores"
            f" · {snapshot.get('process_count', '—')} processes"
        )
        self._kpi_cpu_spark.set_series([(list(self._ring_cpu), COLORS["blue"], 45)])

        self._kpi_ram_value.setText(f"{ram.get('percent', 0):.0f}%" if ram else "—")
        self._kpi_ram_sub.setText(
            f"{format_mb(ram.get('used_mb', 0))} / {format_mb(ram.get('total_mb', 0))}"
        )
        self._kpi_ram_bar.set_value(float(ram.get("percent") or 0))

        if gpu:
            temp = f" · {gpu['temp_c']:.0f}°C" if gpu.get("temp_c") is not None else ""
            self._kpi_gpu_value.setText(f"{gpu['util_percent']:.0f}%")
            gpu_text = (
                f"{gpu['name']}{temp} · "
                f"{format_mb(gpu.get('vram_used_mb', 0))} / {format_mb(gpu.get('vram_total_mb', 0))} VRAM"
            )
            self._kpi_gpu_sub.setText(
                self._kpi_gpu_sub.fontMetrics().elidedText(gpu_text, Qt.ElideRight, 230)
            )
            self._kpi_gpu_sub.setToolTip(gpu_text)
            self._kpi_gpu_bar.set_value(float(gpu["util_percent"]))
        else:
            self._kpi_gpu_value.setText("—")
            self._kpi_gpu_sub.setText("No GPU detected")
            self._kpi_gpu_bar.set_value(0)

        self._kpi_net_value.setText(format_rate(net.get("down_kbps", 0)))
        self._kpi_net_sub.setText(
            f"↓ {format_rate(net.get('down_kbps', 0))} · ↑ {format_rate(net.get('up_kbps', 0))}"
        )
        self._kpi_net_spark.set_series([
            (list(self._ring_down), COLORS["blue"], 40),
            (list(self._ring_up), COLORS["orange"], 0),
        ])

        self._cpu_chart.set_series([
            (list(self._ring_user), COLORS["blue"], 45),
            (list(self._ring_sys), COLORS["orange"], 0),
            (list(self._ring_cpu), COLORS["purple"], 0),
        ])
        swap = snapshot.get("swap") or {}
        self._cpu_stats["total"].setText(f"{cpu_total:.1f}%")
        self._cpu_stats["user"].setText(f"{times.get('user', 0):.1f}%")
        self._cpu_stats["system"].setText(f"{times.get('system', 0):.1f}%")
        self._cpu_stats["idle"].setText(f"{times.get('idle', 0):.1f}%")
        self._cpu_stats["procs"].setText(str(snapshot.get("process_count", "—")))
        self._cpu_stats["swap"].setText(
            f"{format_mb(swap.get('used_mb', 0))} ({swap.get('percent', 0):.0f}%)"
            if swap else "—"
        )
        self._update_core_bars(snapshot.get("cpu_cores") or [])

        disk = snapshot.get("disk_usage") or {}
        self._disk_usage_value.setText(
            f"{disk.get('percent', 0):.0f}% · {disk.get('used_gb', 0):.0f} GB / {disk.get('total_gb', 0):.0f} GB"
            if disk else "—"
        )
        self._disk_bar.set_value(float(disk.get("percent") or 0))
        read_k = float(disk_io.get("read_kbps") or 0)
        write_k = float(disk_io.get("write_kbps") or 0)
        self._disk_peak = max(self._disk_peak * 0.999, read_k, write_k, 1.0)
        self._disk_stats["read"].setText(format_rate(read_k))
        self._disk_stats["write"].setText(format_rate(write_k))
        self._disk_stats["down"].setText(format_rate(net.get("down_kbps", 0)))
        self._disk_stats["up"].setText(format_rate(net.get("up_kbps", 0)))

        self._uptime_label.setText(
            f"up {format_uptime(time.time() - psutil.boot_time())}"
        )

        self._history_chart.set_series([
            (list(self._ring_cpu), COLORS["blue"], 35),
            (list(self._ring_ram), COLORS["green"], 0),
            (list(self._ring_gpu), COLORS["purple"], 0),
        ])
        self._update_history_stats()

        if self._tray is not None:
            self._tray.setToolTip(
                f"Heimdall — CPU {cpu_total:.0f}% · RAM {ram.get('percent', 0):.0f}%"
            )

    def _update_core_bars(self, cores: list) -> None:
        if len(cores) != len(self._core_bars):
            # Rebuild the grid when the logical core count changes.
            while self._core_grid.count():
                item = self._core_grid.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.hide()
                    widget.deleteLater()
            self._core_bars = []
            cols = 4
            for idx in range(len(cores)):
                cell = QWidget()
                cell_layout = QHBoxLayout(cell)
                cell_layout.setContentsMargins(0, 0, 0, 0)
                cell_layout.setSpacing(6)
                caption = _label(f"{idx}", "mono")
                caption.setFixedWidth(22)
                caption.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                bar = MeterBar(COLORS["blue"])
                cell_layout.addWidget(caption)
                cell_layout.addWidget(bar, 1)
                self._core_grid.addWidget(cell, idx // cols, idx % cols)
                self._core_bars.append(bar)
        for bar, value in zip(self._core_bars, cores):
            bar.set_value(float(value or 0))

    def _update_history_stats(self) -> None:
        def stats(values) -> str:
            if not values:
                return "—"
            seq = list(values)
            return (
                f"now {seq[-1]:.1f}% · avg {sum(seq) / len(seq):.1f}%"
                f" · max {max(seq):.1f}% · min {min(seq):.1f}%"
            )

        self._history_stats.setText(
            f"CPU {stats(self._ring_cpu)}    RAM {stats(self._ring_ram)}"
            f"    GPU {stats(self._ring_gpu)}    Net ↓ {stats(self._ring_down)}"
        )

    def _on_history(self, rows: list) -> None:
        self._pending["history"] = False
        if not rows or len(self._ring_cpu) > 30:
            return  # live rings already have fresher 1s data
        self._ring_cpu.clear(); self._ring_ram.clear(); self._ring_gpu.clear()
        self._ring_down.clear(); self._ring_up.clear()
        for row in rows[-RING_SIZE:]:
            self._ring_cpu.append(float(row.get("cpu_percent") or 0))
            self._ring_ram.append(float(row.get("ram_percent") or 0))
            self._ring_gpu.append(float(row.get("gpu_util_percent") or 0))
            self._ring_down.append(float(row.get("net_down_kbps") or 0))
            self._ring_up.append(float(row.get("net_up_kbps") or 0))
        self._update_history_stats()

    def _on_workloads(self, data: dict) -> None:
        self._pending["workloads"] = False
        self._workloads_data = data or {}
        self._render_ollama((data or {}).get("ollama") or {})
        self._render_docker((data or {}).get("docker") or {})
        self._render_processes(
            self._conda_table, self._conda_summary,
            (data or {}).get("conda") or [], is_conda=True,
            empty="No active Conda processes.",
        )
        self._render_processes(
            self._apps_table, self._apps_summary,
            (data or {}).get("apps") or [], is_conda=False,
            empty="No user applications found.",
        )

    def _clear_box(self, box: QVBoxLayout) -> None:
        while box.count():
            item = box.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()  # avoid stale widget painting over new content
                widget.deleteLater()

    def _empty_card(self, title: str, description: str) -> QWidget:
        card = _card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignCenter)
        heading = _label(title, "cardTitle")
        heading.setAlignment(Qt.AlignCenter)
        desc = _label(description, "muted")
        desc.setAlignment(Qt.AlignCenter)
        desc.setWordWrap(True)
        retry = QPushButton("Retry")
        retry.setObjectName("ghostBtn")
        retry.setFixedWidth(120)
        retry.setFixedHeight(32)
        retry.clicked.connect(lambda: self._request("workloads", force=True))
        layout.addWidget(heading)
        layout.addWidget(desc)
        layout.addWidget(retry, 0, Qt.AlignCenter)
        return card

    def _render_ollama(self, ollama: dict) -> None:
        self._clear_box(self._ollama_box)
        if not ollama.get("available"):
            self._ollama_summary.setText("· Unavailable")
            self._ollama_box.addWidget(self._empty_card(
                "Ollama service is not connected",
                "Ollama integration is not active or not reachable on this machine.",
            ))
            return
        models = ollama.get("models") or []
        self._ollama_summary.setText(
            f"· {len(models)} model" + ("s" if len(models) != 1 else "")
        )
        if not models:
            self._ollama_box.addWidget(self._empty_card(
                "No Ollama models loaded",
                "Start or pull a model with Ollama to inspect it here.",
            ))
            return
        table = _table(["Model", "Size", "VRAM", "Expires", ""])
        table.setRowCount(len(models))
        table.setFixedHeight(min(320, 42 + len(models) * 44 + 2))
        for row, model in enumerate(models):
            table.setItem(row, 0, QTableWidgetItem(str(model.get("name", "unknown"))))
            table.setItem(row, 1, QTableWidgetItem(format_mb(model.get("size_mb", 0))))
            table.setItem(row, 2, QTableWidgetItem(format_mb(model.get("vram_mb", 0))))
            table.setItem(row, 3, QTableWidgetItem(str(model.get("expires_at", ""))[:19].replace("T", " ")))
            btn = _action_btn("Unload", "dangerBtn")
            btn.clicked.connect(
                lambda _c=False, m=str(model.get("name", "")): self._unload_model(m)
            )
            table.setCellWidget(row, 4, btn)
        self._ollama_box.addWidget(table)

    def _render_docker(self, docker: dict) -> None:
        self._clear_box(self._docker_box)
        if not docker.get("available"):
            self._docker_summary.setText("· Unavailable")
            self._docker_box.addWidget(self._empty_card(
                "Docker daemon is not connected",
                "Docker integration is not active or /var/run/docker.sock is not reachable.",
            ))
            return
        containers = docker.get("containers") or []
        running = sum(
            1 for c in containers if str(c.get("status", "")).lower() == "running"
        )
        self._docker_summary.setText(
            f"· {len(containers)} container" + ("s" if len(containers) != 1 else "")
            + (f" · {running} running" if running else "")
        )
        if not containers:
            self._docker_box.addWidget(self._empty_card(
                "No Docker containers found",
                "No running or exited containers were reported by Docker.",
            ))
            return
        table = _table(["Container / Image", "Status", "Container ID", "Actions"])
        _stretch_column(table, 0)
        table.setColumnWidth(3, 190)
        table.setRowCount(len(containers))
        table.setFixedHeight(min(340, 42 + len(containers) * 44 + 2))
        for row, cont in enumerate(containers):
            container_item = QTableWidgetItem(
                f"{cont.get('name') or cont.get('id', '')}\n{cont.get('image', '')}"
            )
            table.setItem(row, 0, container_item)
            table.setItem(row, 1, _status_item(str(cont.get("status", "unknown"))))
            table.setItem(row, 2, QTableWidgetItem(str(cont.get("id", ""))))
            cell = QWidget()
            cell_row = QHBoxLayout(cell)
            cell_row.setContentsMargins(0, 0, 0, 0)
            cell_row.addStretch(1)
            is_running = str(cont.get("status", "")).lower() == "running"
            cid = str(cont.get("id", ""))
            cname = str(cont.get("name") or cid)
            main_btn = _action_btn(
                "Stop" if is_running else "Start",
                "dangerBtn" if is_running else "successBtn",
            )
            main_btn.clicked.connect(
                lambda _c=False, cid=cid, name=cname, run=is_running:
                    self._docker_action(cid, "stop" if run else "start", name)
            )
            cell_row.addWidget(main_btn)
            if is_running:
                restart_btn = _action_btn("Restart", "ghostBtn")
                restart_btn.clicked.connect(
                    lambda _c=False, cid=cid, name=cname:
                        self._docker_action(cid, "restart", name)
                )
                cell_row.addWidget(restart_btn)
            table.setCellWidget(row, 3, cell)
        self._docker_box.addWidget(table)

    def _render_processes(self, table, summary, items, is_conda, empty):
        summary.setText(f"· {len(items)} process" + ("es" if len(items) != 1 else ""))
        table.setRowCount(len(items))
        for row, item in enumerate(items):
            primary = item.get("env") if is_conda else item.get("name")
            text = f"{primary or item.get('name', '')}\n{item.get('cmdline', '')}"
            table.setItem(row, 0, QTableWidgetItem(text))
            table.setItem(row, 1, _status_item(str(item.get("status", "unknown"))))
            table.setItem(row, 2, QTableWidgetItem(str(item.get("pid", ""))))
            table.setItem(row, 3, QTableWidgetItem(format_mb(item.get("ram_mb", 0))))
            btn = _action_btn("Kill", "dangerBtn")
            pid = item.get("pid")
            name = str(item.get("name", ""))
            btn.clicked.connect(
                lambda _c=False, pid=pid, name=name: self._confirm_kill(int(pid), name)
            )
            table.setCellWidget(row, 4, btn)
        if not items:
            table.setRowCount(1)
            empty_item = QTableWidgetItem(empty)
            empty_item.setTextAlignment(Qt.AlignCenter)
            table.setItem(0, 0, empty_item)
            table.setSpan(0, 0, 1, table.columnCount())

    def _on_ports(self, ports: list) -> None:
        self._pending["ports"] = False
        self._ports_data = ports or []
        self._render_ports()

    def _render_ports(self) -> None:
        query = self._port_search.text().strip().lower()
        rows = []
        for entry in self._ports_data:
            haystack = " ".join(str(entry.get(k, "")) for k in
                                ("port", "protocol", "address", "name", "pid", "cmdline")).lower()
            if not query or query in haystack:
                rows.append(entry)
        self._ports_count.setText(
            f"{len(rows)} shown" if query else f"{len(rows)} listening"
        )
        table = self._ports_table
        scroll = table.verticalScrollBar().value() if table.rowCount() else 0
        table.setRowCount(len(rows))
        for row, entry in enumerate(rows):
            table.setItem(row, 0, QTableWidgetItem(str(entry.get("port", ""))))
            table.setItem(row, 1, QTableWidgetItem(str(entry.get("protocol", ""))))
            table.setItem(row, 2, QTableWidgetItem(str(entry.get("address", ""))))
            table.setItem(
                row, 3,
                QTableWidgetItem(f"{entry.get('name','')}\n{entry.get('cmdline','')}"),
            )
            pid_value = entry.get("pid")
            table.setItem(row, 4, QTableWidgetItem(str(pid_value) if pid_value else "—"))
            if entry.get("is_dev_port"):
                badge = _label("dev port", "devBadge")
                badge.setAlignment(Qt.AlignCenter)
                table.setCellWidget(row, 5, badge)
            else:
                table.setItem(row, 5, QTableWidgetItem(""))
            pid = entry.get("pid")
            if pid:
                btn = _action_btn("Free Port", "dangerBtn")
                port_no = entry.get("port")
                name = str(entry.get("name", ""))
                btn.clicked.connect(
                    lambda _c=False, pid=int(pid), name=name, port=port_no:
                        self._confirm_free_port(pid, name, port)
                )
                table.setCellWidget(row, 6, btn)
            else:
                table.setItem(row, 6, QTableWidgetItem("—"))
        if not rows:
            table.setRowCount(1)
            item = QTableWidgetItem("No listening ports match your filter.")
            item.setTextAlignment(Qt.AlignCenter)
            table.setItem(0, 0, item)
            table.setSpan(0, 0, 1, table.columnCount())
        table.verticalScrollBar().setValue(scroll)

    def _on_failed(self, task: str, message: str) -> None:
        self._pending[task] = False
        if task == "system":
            self._set_live(stale=True, text="Reconnecting…")
        self.statusBar().showMessage(f"{task} refresh failed: {message}", 8000)

    def _on_action_done(self, message: str, ok: bool) -> None:
        self.statusBar().showMessage(message, 8000)
        self._request("workloads", force=True)
        self._request("ports", force=True)

    # --------------------------------------------------------------- actions
    def _confirm(self, title: str, text: str, confirm_label: str) -> bool:
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Warning)
        box.setWindowTitle("Heimdall")
        box.setText(f"<b>{title}</b>")
        box.setInformativeText(text)
        cancel = box.addButton("Cancel", QMessageBox.RejectRole)
        confirm = box.addButton(confirm_label, QMessageBox.ActionRole)
        confirm.setObjectName("dangerSolidBtn")
        box.setDefaultButton(cancel)
        box.exec_()
        return box.clickedButton() is confirm

    def _confirm_kill(self, pid: int, name: str) -> None:
        if self._confirm(
            "Terminate process?",
            f"This sends SIGTERM to {name} (PID {pid}).",
            "Terminate",
        ):
            self.statusBar().showMessage(f"Terminating {name} (PID {pid})…")
            QMetaObject.invokeMethod(
                self._worker, "do_kill", Qt.QueuedConnection,
                Q_ARG(int, pid), Q_ARG(str, "workload"),
            )

    def _confirm_free_port(self, pid: int, name: str, port) -> None:
        if self._confirm(
            f"Free port {port}?",
            f"This sends SIGTERM to {name} (PID {pid}).",
            "Free Port",
        ):
            self.statusBar().showMessage(f"Freeing port {port} (PID {pid})…")
            QMetaObject.invokeMethod(
                self._worker, "do_kill", Qt.QueuedConnection,
                Q_ARG(int, pid), Q_ARG(str, "port"),
            )

    def _docker_action(self, container_id: str, action: str, name: str) -> None:
        if action in {"stop", "restart"} and not self._confirm(
            f"{action.capitalize()} container {name}?",
            f"This will {action} Docker container '{name}' ({container_id}).",
            action.capitalize(),
        ):
            return
        self.statusBar().showMessage(f"{action.capitalize()}ing {name}…")
        QMetaObject.invokeMethod(
            self._worker, "do_docker", Qt.QueuedConnection,
            Q_ARG(str, container_id), Q_ARG(str, action),
        )

    def _unload_model(self, model: str) -> None:
        if not model or not self._confirm(
            f"Unload {model}?",
            f"This unloads Ollama model '{model}' (keep_alive=0).",
            "Unload",
        ):
            return
        self.statusBar().showMessage(f"Unloading {model}…")
        QMetaObject.invokeMethod(
            self._worker, "do_ollama", Qt.QueuedConnection,
            Q_ARG(str, model), Q_ARG(str, "unload"),
        )


def _status_item(status: str) -> QTableWidgetItem:
    label = status[:1].upper() + status[1:] if status else "Unknown"
    item = QTableWidgetItem(label)
    lowered = status.lower()
    if lowered in {"running", "sleeping", "loaded", "disk-sleep"}:
        item.setForeground(QColor(COLORS["success"]))
    else:
        item.setForeground(QColor(COLORS["on_surface_variant"]))
    return item
