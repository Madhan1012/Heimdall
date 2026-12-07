from pathlib import Path

try:
    import pynvml
    HAS_PYNVML = True
except ImportError:
    HAS_PYNVML = False


class GPUCollector:
    def __init__(self):
        self._nvml_ready = False
        if HAS_PYNVML:
            try:
                pynvml.nvmlInit()
                self._nvml_ready = True
            except Exception:
                self._nvml_ready = False

    def collect(self) -> list[dict]:
        gpus = []
        gpus.extend(self._collect_amd_sysfs())
        if self._nvml_ready:
            gpus.extend(self._collect_nvidia())
        return gpus

    def _collect_amd_sysfs(self) -> list[dict]:
        results = []
        drm_path = Path("/sys/class/drm")
        if not drm_path.exists():
            return results

        for card in sorted(drm_path.glob("card[0-9]*")):
            # Skip connector entries like card0-eDP-1
            if "-" in card.name:
                continue

            device = card / "device"
            vendor = self._read_text(device / "vendor")
            if vendor != "0x1002":  # AMD PCI vendor ID
                continue

            util = self._read_int(device / "gpu_busy_percent")
            vram_used = self._read_int(device / "mem_info_vram_used")
            vram_total = self._read_int(device / "mem_info_vram_total")
            gtt_used = self._read_int(device / "mem_info_gtt_used")
            temp_c = self._read_amd_temp(device)

            results.append({
                "id": card.name,
                "name": f"AMD GPU ({card.name})",
                "vendor": "AMD",
                "util_percent": float(util) if util is not None else 0.0,
                "vram_used_mb": round(vram_used / (1024 ** 2), 1) if vram_used is not None else 0.0,
                "vram_total_mb": round(vram_total / (1024 ** 2), 1) if vram_total is not None else 0.0,
                "gtt_used_mb": round(gtt_used / (1024 ** 2), 1) if gtt_used is not None else None,
                "temp_c": temp_c,
            })

        return results

    def _collect_nvidia(self) -> list[dict]:
        results = []
        try:
            count = pynvml.nvmlDeviceGetCount()
            for idx in range(count):
                handle = pynvml.nvmlDeviceGetHandleByIndex(idx)
                name = pynvml.nvmlDeviceGetName(handle)
                if isinstance(name, bytes):
                    name = name.decode("utf-8", errors="ignore")

                util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
                try:
                    temp = pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU)
                except Exception:
                    temp = None

                results.append({
                    "id": f"nvidia-{idx}",
                    "name": name,
                    "vendor": "NVIDIA",
                    "util_percent": float(util.gpu),
                    "vram_used_mb": round(mem.used / (1024 ** 2), 1),
                    "vram_total_mb": round(mem.total / (1024 ** 2), 1),
                    "gtt_used_mb": None,
                    "temp_c": float(temp) if temp is not None else None,
                })
        except Exception:
            pass
        return results

    @staticmethod
    def _read_text(path: Path) -> str | None:
        try:
            return path.read_text(encoding="utf-8").strip()
        except OSError:
            return None

    @classmethod
    def _read_int(cls, path: Path) -> int | None:
        raw = cls._read_text(path)
        if raw is None:
            return None
        try:
            return int(raw)
        except ValueError:
            return None

    @classmethod
    def _read_amd_temp(cls, device: Path) -> float | None:
        hwmon_dir = device / "hwmon"
        if not hwmon_dir.exists():
            return None
        for hwmon in hwmon_dir.glob("hwmon*"):
            raw = cls._read_int(hwmon / "temp1_input")
            if raw is not None:
                return round(raw / 1000.0, 1)
        return None


if __name__ == "__main__":
    import json

    collector = GPUCollector()
    print(json.dumps(collector.collect(), indent=2))