from app.collectors.gpu import GPUCollector
from app.collectors.ports import PortCollector
from app.collectors.system import SystemCollector
from app.collectors.workloads import WorkloadCollector


def test_system_collector_shape():
    data = SystemCollector().collect()
    for key in ("timestamp", "cpu_total", "cpu_cores", "ram", "swap", "disk_io", "net_io"):
        assert key in data
    assert isinstance(data["cpu_cores"], list)
    assert data["ram"]["total_mb"] > 0


def test_port_collector_returns_list():
    ports = PortCollector().collect()
    assert isinstance(ports, list)
    if ports:
        for key in ("port", "protocol", "pid", "name", "is_dev_port"):
            assert key in ports[0]


def test_workload_collector_shape():
    data = WorkloadCollector().collect()
    assert set(data.keys()) == {"apps", "conda", "docker", "ollama"}
    assert isinstance(data["apps"], list)
    assert isinstance(data["conda"], list)
    assert "available" in data["docker"]
    assert "available" in data["ollama"]


def test_gpu_collector_returns_list():
    gpus = GPUCollector().collect()
    assert isinstance(gpus, list)
    if gpus:
        for key in ("id", "name", "vendor", "util_percent", "vram_used_mb"):
            assert key in gpus[0]