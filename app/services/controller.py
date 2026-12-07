import os
import psutil
from app.database.repository import MetricsRepository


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