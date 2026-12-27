"""Background collector/action worker.

Runs on its own QThread so Docker/Ollama network calls (up to a few
seconds) never freeze the UI. The window emits the ``request_*`` signals;
because the worker lives in another thread, Qt queues those calls.
"""

from __future__ import annotations

from PyQt5.QtCore import QObject, pyqtSignal

from app.collectors.gpu import GPUCollector
from app.collectors.ports import PortCollector
from app.collectors.system import SystemCollector
from app.collectors.workloads import WorkloadCollector


class CollectorWorker(QObject):
    # requests (window -> worker)
    request_system = pyqtSignal()
    request_workloads = pyqtSignal()
    request_ports = pyqtSignal()
    request_history = pyqtSignal()

    # results (worker -> window)
    system_ready = pyqtSignal(dict, list)
    workloads_ready = pyqtSignal(dict)
    ports_ready = pyqtSignal(list)
    history_ready = pyqtSignal(list)
    action_done = pyqtSignal(str, bool)  # message, ok
    failed = pyqtSignal(str, str)  # task, message

    def __init__(self, controller, repo, parent=None):
        super().__init__(parent)
        self._controller = controller
        self._repo = repo
        self._system = SystemCollector()
        self._gpu = GPUCollector()
        self._workloads = WorkloadCollector()
        self._ports = PortCollector()

        self.request_system.connect(self.poll_system)
        self.request_workloads.connect(self.poll_workloads)
        self.request_ports.connect(self.poll_ports)
        self.request_history.connect(self.poll_history)

    # -- polls ---------------------------------------------------------
    def poll_system(self) -> None:
        try:
            snapshot = self._system.collect()
            gpus = self._gpu.collect()
            self.system_ready.emit(snapshot, gpus)
        except Exception as exc:  # psutil/network hiccups shouldn't kill the UI
            self.failed.emit("system", str(exc))

    def poll_workloads(self) -> None:
        try:
            self.workloads_ready.emit(self._workloads.collect())
        except Exception as exc:
            self.failed.emit("workloads", str(exc))

    def poll_ports(self) -> None:
        try:
            self.ports_ready.emit(self._ports.collect())
        except Exception as exc:
            self.failed.emit("ports", str(exc))

    def poll_history(self) -> None:
        try:
            self.history_ready.emit(self._repo.get_history(minutes=60))
        except Exception as exc:
            self.failed.emit("history", str(exc))

    # -- actions (slots invoked via QMetaObject from the window) -------
    def do_kill(self, pid: int, target_type: str) -> None:
        ok, message = self._controller.kill_process(int(pid), target_type=target_type)
        self.action_done.emit(message, ok)

    def do_docker(self, container_id: str, action: str) -> None:
        _ok, _state, message = self._controller.docker_action(container_id, action)
        self.action_done.emit(message, _ok)

    def do_ollama(self, model: str, action: str) -> None:
        ok, message = self._controller.ollama_action(model, action)
        self.action_done.emit(message, ok)
