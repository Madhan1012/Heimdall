"""Pure display helpers (no Qt) so they stay unit-testable headlessly."""


def clamp_percent(value: float) -> float:
    return max(0.0, min(100.0, float(value or 0.0)))


def format_uptime(seconds: float) -> str:
    total = max(0, int(seconds or 0))
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    if days:
        return f"{days}d {hours}h"
    if hours:
        return f"{hours}h {minutes}m"
    if minutes:
        return f"{minutes}m {secs:02d}s"
    return f"{secs}s"


def format_rate(kbps: float) -> str:
    """Collectors report KB/s (they call it kbps); show human units."""
    value = float(kbps or 0.0)
    if value >= 1024:
        return f"{value / 1024:.1f} MB/s"
    return f"{value:.0f} KB/s"


def format_mb(mb: float) -> str:
    value = float(mb or 0.0)
    if value >= 1024:
        return f"{value / 1024:.1f} GB"
    return f"{value:.0f} MB"
