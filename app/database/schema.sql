CREATE TABLE IF NOT EXISTS metrics_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    recorded_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    cpu_percent REAL NOT NULL,
    ram_used_mb REAL NOT NULL,
    ram_percent REAL NOT NULL,
    gpu_util_percent REAL,
    gpu_vram_used_mb REAL,
    disk_read_kbps REAL NOT NULL,
    disk_write_kbps REAL NOT NULL,
    net_up_kbps REAL NOT NULL,
    net_down_kbps REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_metrics_recorded_at
    ON metrics_history (recorded_at);

CREATE TABLE IF NOT EXISTS action_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    executed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    target_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    action TEXT NOT NULL,
    status TEXT NOT NULL,
    details TEXT
);