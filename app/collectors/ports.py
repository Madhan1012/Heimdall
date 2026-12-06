import socket
import psutil

COMMON_DEV_PORTS = {
    3000,
    3001,
    4200,
    5000,
    5173,
    5432,
    6379,
    8000,
    8080,
    8081,
    8888,
    9000,
    11434,
    27017,
    5000,
    5173,
    6000,
    6001,
    6002,
    6003,
    6004,
    6005,
    6006,
    6007,
    6008,
    6009,
    6010,
    8000,
    8010,
}


class PortCollector:
    def collect(self) -> list[dict]:
        ports = []
        seen = set()

        try:
            connections = psutil.net_connections(kind="inet")
        except psutil.AccessDenied:
            return []

        for conn in connections:
            if not conn.laddr:
                continue

            is_tcp_listen = (
                conn.type == socket.SOCK_STREAM and conn.status == psutil.CONN_LISTEN
            )
            is_udp_bound = conn.type == socket.SOCK_DGRAM and conn.laddr.port > 0

            if not (is_tcp_listen or is_udp_bound):
                continue

            protocol = "TCP" if conn.type == socket.SOCK_STREAM else "UDP"
            port = conn.laddr.port
            pid = conn.pid

            # Avoid duplicate rows when a process binds both 0.0.0.0 and ::
            key = (port, protocol, pid)
            if key in seen:
                continue
            seen.add(key)

            name, cmdline, cwd = self._resolve_process(pid)

            ports.append(
                {
                    "port": port,
                    "protocol": protocol,
                    "address": conn.laddr.ip,
                    "pid": pid,
                    "name": name,
                    "cmdline": cmdline,
                    "cwd": cwd,
                    "is_dev_port": port in COMMON_DEV_PORTS,
                }
            )

        # Sort by port number ascending
        ports.sort(key=lambda item: (item["port"], item["protocol"]))
        return ports

    @staticmethod
    def _resolve_process(pid: int | None) -> tuple[str, str, str]:
        if pid is None:
            return ("unknown (root/protected)", "", "")

        try:
            proc = psutil.Process(pid)
            name = proc.name()
            cmdline = " ".join(proc.cmdline()) or name
            try:
                cwd = proc.cwd()
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                cwd = ""
            return (name, cmdline, cwd)
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            return ("restricted", "", "")


if __name__ == "__main__":
    import json

    collector = PortCollector()
    print(json.dumps(collector.collect(), indent=2))
