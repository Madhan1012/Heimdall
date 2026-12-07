import json
import platform
import socket
import time
import psutil
from flask import Blueprint, Response, current_app, jsonify, request, stream_with_context

from app.collectors.ports import PortCollector
from app.collectors.system import SystemCollector
from app.collectors.workloads import WorkloadCollector

api_bp = Blueprint("api", __name__, url_prefix="/api")

port_collector = PortCollector()
workload_collector = WorkloadCollector()


@api_bp.get("/status")
def system_status():
    uptime_seconds = int(time.time() - psutil.boot_time())
    return jsonify({
        "hostname": socket.gethostname(),
        "kernel": platform.release(),
        "uptime_seconds": uptime_seconds,
    })


@api_bp.get("/metrics/stream")
def metrics_stream():
    def generate():
        stream_collector = SystemCollector()
        while True:
            time.sleep(1)
            payload = stream_collector.collect()
            yield f"data: {json.dumps(payload)}\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@api_bp.get("/metrics/history")
def metrics_history():
    minutes = request.args.get("minutes", default=60, type=int)
    repo = current_app.config["REPO"]
    return jsonify(repo.get_history(minutes=minutes))


@api_bp.get("/workloads")
def get_workloads():
    return jsonify(workload_collector.collect())


@api_bp.get("/ports")
def get_ports():
    return jsonify(port_collector.collect())


@api_bp.delete("/ports/<int:pid>")
def free_port(pid: int):
    controller = current_app.config["CONTROLLER"]
    ok, message = controller.kill_process(pid, target_type="port")
    status_code = 200 if ok else 400
    return jsonify({
        "pid": pid,
        "status": "success" if ok else "error",
        "message": message,
    }), status_code


@api_bp.delete("/workloads/<int:pid>")
def kill_workload(pid: int):
    controller = current_app.config["CONTROLLER"]
    ok, message = controller.kill_process(pid, target_type="workload")
    status_code = 200 if ok else 400
    return jsonify({
        "pid": pid,
        "status": "success" if ok else "error",
        "message": message,
    }), status_code