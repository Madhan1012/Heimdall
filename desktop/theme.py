"""Design tokens lifted from the HTML templates (light macOS palette)."""

COLORS = {
    "primary": "#0066D6",
    "blue": "#007AFF",
    "green": "#34C759",
    "red": "#FF3B30",
    "orange": "#FF9F0A",
    "purple": "#AF52DE",
    "background": "#F5F5F7",
    "surface": "#FFFFFF",
    "surface_container": "#F2F2F7",
    "surface_high": "#E8E8ED",
    "on_surface": "#1D1D1F",
    "on_surface_variant": "#6E6E73",
    "success": "#1E8E3E",
    "success_container": "#E4F8E9",
    "on_success_container": "#0F5B25",
    "warning_container": "#FFF3E0",
    "on_warning_container": "#7A3E00",
    "error": "#D92B22",
    "error_container": "#FFE8E6",
    "on_error_container": "#93000A",
    "gpu_container": "#F5EAFA",
    "on_gpu_container": "#5D1B82",
    "outline": "#86868B",
    "outline_variant": "#D2D2D7",
}

STYLESHEET = """
QMainWindow, QWidget#root { background: #F5F5F7; color: #1D1D1F; }
QFrame#header { background: rgba(255,255,255,0.9); border-bottom: 1px solid #D2D2D7; }
QFrame#card {
    background: #FFFFFF; border: 1px solid #D2D2D7; border-radius: 16px;
}
QFrame#card QFrame#inner {
    background: #FAFAFC; border: 1px solid #D2D2D7; border-radius: 12px;
}
QLabel#appTitle { font-size: 16px; font-weight: 600; color: #1D1D1F; }
QLabel#logo {
    background: #0066D6; color: #FFFFFF; border-radius: 6px;
    font-size: 14px; font-weight: 700;
}
QLabel#pill {
    background: #F2F2F7; color: #6E6E73; border: 1px solid rgba(210,210,215,0.6);
    border-radius: 9px; padding: 2px 10px; font-family: "JetBrains Mono", monospace;
    font-size: 12px;
}
QLabel#liveBadge {
    background: #E4F8E9; color: #0F5B25; border-radius: 9px;
    padding: 3px 10px; font-size: 12px; font-weight: 500;
}
QLabel#liveBadge[stale="true"] { background: #FFF3E0; color: #7A3E00; }
QLabel#sectionTitle {
    font-size: 11px; font-weight: 600; letter-spacing: 1.2px;
    color: #6E6E73; text-transform: uppercase;
}
QLabel#cardTitle { font-size: 15px; font-weight: 600; color: #1D1D1F; }
QLabel#kpiLabel {
    font-size: 11px; font-weight: 600; letter-spacing: 0.6px;
    color: #6E6E73; text-transform: uppercase;
}
QLabel#kpiValue { font-size: 26px; font-weight: 700; color: #1D1D1F; }
QLabel#kpiSub { font-size: 12px; color: #6E6E73; }
QLabel#muted { font-size: 13px; color: #6E6E73; }
QLabel#statLabel { font-size: 11px; color: #6E6E73; text-transform: uppercase; letter-spacing: 0.6px; font-weight: 600; }
QLabel#statValue { font-size: 14px; font-weight: 600; color: #1D1D1F; }
QLabel#mono { font-family: "JetBrains Mono", monospace; font-size: 12px; color: #1D1D1F; }
QLabel#devBadge {
    background: #FFF3E0; color: #7A3E00; border-radius: 7px; padding: 1px 7px; font-size: 11px; font-weight: 600;
}

QPushButton#navBtn {
    background: transparent; border: none; border-radius: 6px;
    padding: 5px 18px; font-size: 13px; font-weight: 500; color: #6E6E73;
}
QPushButton#navBtn:hover { color: #1D1D1F; }
QPushButton#navBtn:checked { background: #FFFFFF; color: #1D1D1F; }

QPushButton { border-radius: 8px; padding: 6px 14px; font-size: 13px; font-weight: 500; }
QPushButton#primaryBtn { background: #0066D6; color: #FFFFFF; border: 1px solid #0066D6; }
QPushButton#primaryBtn:hover { background: #0077E6; }
QPushButton#dangerBtn {
    background: #FFE8E6; color: #93000A; border: 1px solid rgba(217,43,34,0.35);
}
QPushButton#dangerBtn:hover { background: #FFDAD6; }
QPushButton#dangerSolidBtn { background: #D92B22; color: #FFFFFF; border: 1px solid #D92B22; }
QPushButton#successBtn {
    background: #E4F8E9; color: #0F5B25; border: 1px solid rgba(30,142,62,0.35);
}
QPushButton#ghostBtn {
    background: #FFFFFF; color: #1D1D1F; border: 1px solid #D2D2D7;
}
QPushButton#ghostBtn:hover { background: #F2F2F7; }
QPushButton:disabled { color: #AEAEB2; background: #F2F2F7; border-color: #D2D2D7; }

QLineEdit#search {
    background: #FFFFFF; border: 1px solid #D2D2D7; border-radius: 10px;
    padding: 6px 12px; font-size: 13px; color: #1D1D1F;
}
QLineEdit#search:focus { border-color: #007AFF; }

QTableWidget {
    background: #FFFFFF; border: 1px solid #D2D2D7; border-radius: 12px;
    gridline-color: #E8E8ED; font-size: 13px; color: #1D1D1F;
    selection-background-color: #E5F1FF; selection-color: #1D1D1F;
}
QHeaderView::section {
    background: #F2F2F7; color: #6E6E73; border: none;
    border-bottom: 1px solid #D2D2D7; padding: 8px; font-size: 11px;
    font-weight: 600; letter-spacing: 0.6px; text-transform: uppercase;
}
QTableWidget::item:selected { background: #E5F1FF; }

QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #C7C7CC; border-radius: 5px; min-height: 30px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: #C7C7CC; border-radius: 5px; min-width: 30px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

QMessageBox { background: #FFFFFF; }
QMessageBox QLabel { color: #1D1D1F; font-size: 14px; }
QStatusBar { background: transparent; color: #6E6E73; font-size: 12px; }
"""
