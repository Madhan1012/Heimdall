import re
import psutil
import requests

try:
    import docker
    HAS_DOCKER = True
except ImportError:
    HAS_DOCKER = False

OLLAMA_BASE_URL = "http://127.0.0.1:11434"

# Common user-session background daemons to hide from "User Applications"
IGNORED_USER_DAEMONS = {
    "systemd",
    "dbus-daemon",
    "dbus-broker",
    "dbus-broker-launch",
    "pipewire",
    "pipewire-pulse",
    "wireplumber",
    "at-spi-bus-launcher",
    "at-spi2-registryd",
    "gvfsd",
    "gvfsd-fuse",
    "gvfs-udisks2-volume-monitor",
    "xdg-desktop-portal",
    "xdg-document-portal",
    "xdg-permission-store",
    "dconf-service",
    "gnome-keyring-daemon",
    "ssh-agent",
}

CONDA_ENV_PATTERN = re.compile(
    r"(?:miniconda\d*|anaconda\d*|mambaforge|miniforge\d*|conda)/envs/([^/]+)/"
)
CONDA_BASE_PATTERN = re.compile(
    r"(?:miniconda\d*|anaconda\d*|mambaforge|miniforge\d*)/bin/"
)


class WorkloadCollector:
    def collect(self) -> dict:
        apps = []
        conda_procs = []

        attrs = ["pid", "name", "uids", "memory_info", "cmdline", "exe", "status"]

        for proc in psutil.process_iter(attrs=attrs):
            try:
                info = proc.info
                uids = info.get("uids")
                if not uids or uids.real < 1000:
                    continue

                name = info.get("name") or ""
                if name in IGNORED_USER_DAEMONS or name.startswith(
                    ("gvfs", "xdg-desktop-portal")
                ):
                    continue

                mem_info = info.get("memory_info")
                ram_mb = round(mem_info.rss / (1024**2), 1) if mem_info else 0.0
                cmdline = " ".join(info.get("cmdline") or []) or name
                exe = info.get("exe") or ""

                conda_env = self._detect_conda_env(proc, exe)

                entry = {
                    "pid": info["pid"],
                    "name": name,
                    "cmdline": cmdline,
                    "ram_mb": ram_mb,
                    "status": info.get("status", "unknown"),
                }

                if conda_env:
                    entry["env"] = conda_env
                    conda_procs.append(entry)
                else:
                    apps.append(entry)

            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        # Sort heaviest RAM consumers first
        apps.sort(key=lambda item: item["ram_mb"], reverse=True)
        conda_procs.sort(key=lambda item: (item["env"], -item["ram_mb"]))

        return {
            "apps": apps,
            "conda": conda_procs,
            "docker": self._collect_docker(),
            "ollama": self._collect_ollama(),
        }

    @staticmethod
    def _collect_docker() -> dict:
        if not HAS_DOCKER:
            return {"available": False, "containers": []}
        try:
            client = docker.from_env(timeout=2)
            containers = []
            for c in client.containers.list(all=True):
                containers.append({
                    "id": c.short_id,
                    "name": c.name,
                    "image": c.image.tags[0] if c.image.tags else c.image.short_id,
                    "status": c.status,  # running, exited, paused, etc.
                })
            client.close()
            return {"available": True, "containers": containers}
        except Exception:
            return {"available": False, "containers": []}

    @staticmethod
    def _collect_ollama() -> dict:
        try:
            res = requests.get(f"{OLLAMA_BASE_URL}/api/ps", timeout=1.5)
            res.raise_for_status()
            data = res.json()
            models = []
            for m in data.get("models", []):
                size_vram = m.get("size_vram", 0)
                size_total = m.get("size", 0)
                models.append({
                    "name": m.get("name", "unknown"),
                    "size_mb": round(size_total / (1024 ** 2), 1),
                    "vram_mb": round(size_vram / (1024 ** 2), 1),
                    "expires_at": m.get("expires_at", ""),
                })
            return {"available": True, "models": models}
        except Exception:
            return {"available": False, "models": []}

    @staticmethod
    def _detect_conda_env(proc: psutil.Process, exe: str) -> str | None:
        if exe:
            match = CONDA_ENV_PATTERN.search(exe)
            if match:
                return match.group(1)
            if CONDA_BASE_PATTERN.search(exe):
                return "base"

        # Fallback: check CONDA_DEFAULT_ENV for scripts spawned inside an active env
        try:
            env_vars = proc.environ()
            conda_env = env_vars.get("CONDA_DEFAULT_ENV")
            if conda_env and (
                "python" in proc.name().lower() or "conda" in exe.lower()
            ):
                return conda_env
        except (psutil.AccessDenied, psutil.NoSuchProcess, psutil.ZombieProcess):
            pass

        return None


if __name__ == "__main__":
    import json

    collector = WorkloadCollector()
    data = collector.collect()
    print(
        f"Found {len(data['apps'])} user apps and {len(data['conda'])} conda processes.\n"
    )
    print(
        json.dumps(
            {
                "conda": data["conda"],
                "top_5_apps": data["apps"][:5],
            },
            indent=2,
        )
    )
