<div align="center">

# Heimdall

**A lightweight, browser-based system & local AI workstation cockpit for Linux.**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.x-000000?style=flat-square&logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![Platform](https://img.shields.io/badge/Linux-Arch%20%7C%20systemd-1793D1?style=flat-square&logo=archlinux&logoColor=white)](https://archlinux.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green?style=flat-square)](LICENSE)

*Monitor CPU, AMD/NVIDIA GPUs, RAM, Disk & Network I/O, Docker containers, Conda environments, local Ollama models, and active ports from a single localhost tab.*

</div>

---

<!-- Replace with a 10-second screen recording (e.g., via peek, obs, or wl-screenrec) -->
<p align="center">
  <img src="docs/assets/demo.gif" alt="Heimdall Dashboard Demo" width="100%" />
</p>

## Why Heimdall?

Checking a Linux dev machine usually means juggling five terminal tools (`btop`, `nvidia-smi`, `docker ps`, `ollama ps`, and `ss -tulpn`). **Heimdall** consolidates live hardware telemetry, 24-hour SQLite history, and actionable developer workload controls into one low-overhead (`< 60 MB` RAM) local web interface—styled with a clean, light macOS-inspired glass UI.

## Features

### 1. System Resources (Live + 24h History)
- **1-second SSE Streaming:** Real-time per-core and total CPU utilization, RAM/Swap usage, Disk Read/Write throughput, and Network Upload/Download rates without page reloads.
- **Native GPU Telemetry:** Reads AMD integrated/discrete GPUs directly from Linux `sysfs` (`/sys/class/drm`, `/sys/class/hwmon`) with zero extra dependencies, plus dedicated NVIDIA GPUs via `nvidia-ml-py`.
- **Rolling SQLite History:** A background daemon logs snapshots every 5 seconds and automatically prunes records older than 24 hours to power `15m / 1h / 6h / 24h` Chart.js sparklines.

### 2. Active Workloads (Non-System)
- **Local AI (Ollama):** Inspects `localhost:4003/api/ps` to display loaded models, VRAM footprint, and expiration—with one-click **Load / Unload** controls.
- **Docker Containers:** Lists containers via `/var/run/docker.sock` with **Start / Stop / Restart** actions.
- **Conda Environments:** Inspects `/proc/<pid>/exe` and process environments to group active Python/Conda workloads by environment name.
- **User Applications:** Filters out kernel threads and background session daemons (`UID >= 1000`) to surface actual user apps sorted by memory usage.

### 3. Local Network Ports
- Lists all listening TCP and bound UDP sockets mapped to their owning PID, process name, full command line, and working directory.
- Highlights common developer ports (`3000`, `5000`, `5173`, `8000`, `8080`, `4003`, etc.) and provides a **Free Port** (`SIGTERM` → `SIGKILL`) action.

---

## Quick Start

### Prerequisites
- Linux (built and tested on Arch-based distributions)
- Python 3.11+
- *(Optional)* Docker daemon, Ollama (`localhost:4003`), or NVIDIA drivers (`nvidia-ml-py`)—Heimdall degrades gracefully if any of these are absent.

### Installation

```bash
git clone https://github.com/Madhan1012/heimdall.git
cd heimdall

# Create and activate an isolated environment (Conda or venv)
conda create -n heim python=3.11 -y
conda activate heim

# Install dependencies
pip install -r requirements.txt
```

### Desktop Widget (PyQt5)

A lightweight native desktop version of the dashboard — no browser and no
Flask server required. It reuses the same collectors/controllers directly,
polls system metrics every second (workloads/ports every 5s) on a background
thread, and lives in the system tray when closed.

```bash
conda activate heim        # use the `heim` conda env for everything
pip install PyQt5          # if not already installed via requirements.txt

python -m desktop          # or: python run_desktop.py
python -m desktop --refresh 2   # slower system refresh (seconds)
```

Features mirror the web UI: Resources (CPU/RAM/GPU/network KPIs, per-core
bars, disk I/O, 60m history), Workloads (Ollama unload, Docker
start/stop/restart, Conda + user-app terminate), and Ports (search, dev-port
badges, free port) — all destructive actions ask for confirmation first.
