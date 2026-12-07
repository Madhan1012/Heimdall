import threading
from app.collectors.gpu import GPUCollector
from app.collectors.system import SystemCollector
from app.database.repository import MetricsRepository


class MetricsPoller:
    def __init__(self, repo: MetricsRepository, interval_seconds: int = 5):
        self.repo = repo
        self.interval = interval_seconds
        self.collector = SystemCollector()
        self.gpu_collector = GPUCollector()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, name="heimdall-poller", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2)

    def _run(self) -> None:
        tick = 0
        while not self._stop_event.wait(self.interval):
            try:
                snapshot = self.collector.collect()
                gpus = self.gpu_collector.collect()
                primary_gpu = gpus[0] if gpus else None
                self.repo.insert_metric(
                    snapshot,
                    gpu_util=primary_gpu["util_percent"] if primary_gpu else None,
                    gpu_vram_mb=primary_gpu["vram_used_mb"] if primary_gpu else None,
                )
                tick += 1
                if tick % 120 == 0:
                    self.repo.prune_old_metrics(hours=24)
            except Exception as exc:
                print(f"[poller] error: {exc}")


if __name__ == "__main__":
    import json
    import time

    repo = MetricsRepository()
    poller = MetricsPoller(repo, interval_seconds=2)
    poller.start()
    print("Polling for 6 seconds...")
    time.sleep(6.5)
    poller.stop()

    rows = repo.get_history(minutes=5)
    print(f"Saved {len(rows)} rows to {repo.db_path.name}:")
    print(json.dumps(rows, indent=2))