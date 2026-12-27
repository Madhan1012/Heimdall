"""Entry point for the Heimdall desktop widget.

Run with the conda env (never the default python)::

    conda run -n heim python -m desktop
    # or: conda activate heim && python run_desktop.py
"""

from __future__ import annotations

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="heimdall-desktop")
    parser.add_argument(
        "--refresh", type=int, default=1,
        help="System metrics refresh interval in seconds (default: 1)",
    )
    args = parser.parse_args(argv)

    try:
        from PyQt5.QtWidgets import QApplication
    except ImportError:
        print(
            "PyQt5 is not installed in this environment.\n"
            "Install it into the 'heim' conda env:\n"
            "  conda run -n heim pip install PyQt5\n"
            "then launch with:\n"
            "  conda run -n heim python -m desktop",
            file=sys.stderr,
        )
        return 2

    from app.database.repository import MetricsRepository
    from app.services.controller import SystemController
    from desktop.theme import STYLESHEET
    from desktop.window import HeimdallWindow
    from desktop.workers import CollectorWorker

    app = QApplication(sys.argv[:1])
    app.setApplicationName("Heimdall")
    app.setOrganizationName("Heimdall")
    app.setStyleSheet(STYLESHEET)

    from PyQt5.QtCore import QThread

    repo = MetricsRepository()
    controller = SystemController(repo)
    worker = CollectorWorker(controller, repo)

    thread = QThread(app)
    worker.moveToThread(thread)
    thread.start()

    window = HeimdallWindow(worker, refresh_seconds=args.refresh)
    if getattr(window, "_tray", None) is not None:
        # Closing hides to the tray instead of quitting.
        app.setQuitOnLastWindowClosed(False)
    window.show()

    exit_code = app.exec_()
    thread.quit()
    thread.wait(3000)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
