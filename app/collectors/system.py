import time
from datetime import datetime, timezone
import psutil


class SystemCollector:
    def __init__(self):

        psutil.cpu_percent(interval=None, percpu=True)
        psutil.cpu_times_percent(interval=None)
        self._last_disk = psutil.disk_io_counters()
        self._last_net = psutil.net_io_counters()
        self._last_time = time.monotonic()

    def collect(self) -> dict:
        now = time.monotonic()
        elapsed = max(now - self._last_time, 0.001)

        # CPU
        cpu_cores = psutil.cpu_percent(interval=None, percpu=True)
        cpu_total = round(sum(cpu_cores) / len(cpu_cores), 1) if cpu_cores else 0.0
        cpu_times = psutil.cpu_times_percent(interval=None)
        cpu_user = round(getattr(cpu_times, "user", 0.0) + getattr(cpu_times, "nice", 0.0), 1)
        cpu_system = round(getattr(cpu_times, "system", 0.0) + getattr(cpu_times, "irq", 0.0) + getattr(cpu_times, "softirq", 0.0), 1)
        cpu_idle = round(getattr(cpu_times, "idle", max(0.0, 100.0 - cpu_total)), 1)

        # RAM & Swap
        vm = psutil.virtual_memory()
        sw = psutil.swap_memory()

        # Disk Usage & I/O
        du = psutil.disk_usage("/")
        disk = psutil.disk_io_counters()
        disk_read_kbps = round(
            (disk.read_bytes - self._last_disk.read_bytes) / 1024 / elapsed, 1
        )
        disk_write_kbps = round(
            (disk.write_bytes - self._last_disk.write_bytes) / 1024 / elapsed, 1
        )

        # Network I/O
        net = psutil.net_io_counters()
        net_up_kbps = round(
            (net.bytes_sent - self._last_net.bytes_sent) / 1024 / elapsed, 1
        )
        net_down_kbps = round(
            (net.bytes_recv - self._last_net.bytes_recv) / 1024 / elapsed, 1
        )

        # Update state for next time step
        self._last_net = net
        self._last_disk = disk
        self._last_time = now

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "cpu_total": cpu_total,
            "cpu_cores": cpu_cores,
            "cpu_times": {
                "user": cpu_user,
                "system": cpu_system,
                "idle": cpu_idle,
            },
            "cpu_count": {
                "physical": psutil.cpu_count(logical=False) or len(cpu_cores),
                "logical": psutil.cpu_count(logical=True) or len(cpu_cores),
            },
            "process_count": len(psutil.pids()),
            "ram": {
                "used_mb": round(vm.used / (1024**2), 1),
                "total_mb": round(vm.total / (1024**2), 1),
                "cached_mb": round(getattr(vm, "cached", 0) / (1024**2), 1),
                "percent": vm.percent,
            },
            "swap": {
                "used_mb": round(sw.used / (1024**2), 1),
                "total_mb": round(sw.total / (1024**2), 1),
                "percent": sw.percent,
            },
            "disk_usage": {
                "mount": "/",
                "used_gb": round(du.used / (1024**3), 2),
                "total_gb": round(du.total / (1024**3), 2),
                "percent": du.percent,
            },
            "disk_io": {
                "read_kbps": max(disk_read_kbps, 0.0),
                "write_kbps": max(disk_write_kbps, 0.0),
            },
            "net_io": {
                "up_kbps": max(net_up_kbps, 0.0),
                "down_kbps": max(net_down_kbps, 0.0),
            },
        }


if __name__ == "__main__":
    import json

    collector = SystemCollector()
    for _ in range(3):
        time.sleep(1)
        print(json.dumps(collector.collect(), indent=2))
