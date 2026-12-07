import os
import psutil
import requests
from app.database.repository import MetricsRepository

try:
    import docker
    HAS_DOCKER = True
except ImportError:
    HAS_DOCKER = False


class SystemController:
    def __init__(self, repo: MetricsRepository):
        self.repo = repo
        self._self_pid = os.getpid()
        self._current_uid = os.getuid()

    def kill_process(self, pid: int, target_type: str = "port") -> tuple[bool, str]:
        # Hard safety guardrails
        if pid <= 1 or pid == self._self_pid:
            msg = f"Refused to terminate protected PID {pid}."
            self.repo.log_action(target_type, str(pid), "kill", "error", msg)
            return False, msg

        try:
            proc = psutil.Process(pid)
            uids = proc.uids()
            if uids.real < 1000 or uids.real != self._current_uid:
                msg = f"Refused to terminate system or non-owned process (PID {pid})."
                self.repo.log_action(target_type, str(pid), "kill", "error", msg)
                return False, msg

            proc_name = proc.name()
            proc.terminate()  # Sends SIGTERM (graceful shutdown)
            try:
                proc.wait(timeout=3)
            except psutil.TimeoutExpired:
                proc.kill()  # Escalate to SIGKILL if it ignores SIGTERM

            msg = f"Terminated {proc_name} (PID {pid})."
            self.repo.log_action(target_type, str(pid), "kill", "success", msg)
            return True, msg

        except psutil.NoSuchProcess:
            msg = f"Process {pid} no longer exists."
            self.repo.log_action(target_type, str(pid), "kill", "error", msg)
            return False, msg
        except psutil.AccessDenied:
            msg = f"Permission denied terminating PID {pid}."
            self.repo.log_action(target_type, str(pid), "kill", "error", msg)
            return False, msg

    def docker_action(self, container_id: str, action: str) -> tuple[bool, str, str]:
        if action not in {"start", "stop", "restart"}:
            return False, "unknown", f"Unsupported Docker action: {action}"
        if not HAS_DOCKER:
            return False, "unavailable", "Docker SDK not installed."

        try:
            client = docker.from_env(timeout=5)
            container = client.containers.get(container_id)
            getattr(container, action)()
            container.reload()
            state = container.status
            client.close()

            msg = f"Container {container.name} ({container_id}) {action}ed."
            self.repo.log_action("docker", container_id, action, "success", msg)
            return True, state, msg
        except Exception as exc:
            msg = f"Docker {action} failed for {container_id}: {exc}"
            self.repo.log_action("docker", container_id, action, "error", msg)
            return False, "error", msg

    def ollama_action(self, model: str, action: str) -> tuple[bool, str]:
        if action not in {"load", "unload"}:
            return False, f"Unsupported Ollama action: {action}"

        keep_alive = 0 if action == "unload" else "5m"
        try:
            res = requests.post(
                "http://127.0.0.1:11434/api/generate",
                json={"model": model, "keep_alive": keep_alive},
                timeout=30,
            )
            res.raise_for_status()
            msg = f"Model '{model}' {action}ed."
            self.repo.log_action("ollama", model, action, "success", msg)
            return True, msg
        except Exception as exc:
            msg = f"Ollama {action} failed for '{model}': {exc}"
            self.repo.log_action("ollama", model, action, "error", msg)
            return False, msg