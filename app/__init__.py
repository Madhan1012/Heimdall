from flask import Flask, render_template
from app.api.routes import api_bp
from app.database.repository import MetricsRepository
from app.services.controller import SystemController
from app.services.poller import MetricsPoller

def create_app() -> Flask:
    app = Flask(__name__)

    repo = MetricsRepository()
    controller = SystemController(repo)
    poller = MetricsPoller(repo, interval_seconds=5)
    poller.start()
    
    app.config["REPO"] = repo
    app.config["CONTROLLER"] = controller
    app.config["POLLER"] = poller

    @app.get("/")
    def index():
        return render_template("landing_page.html")

    @app.get("/resources")
    def resources():
        return render_template("system_resources.html")

    @app.get("/workloads")
    def workloads():
        return render_template("active_workload.html")

    @app.get("/ports")
    def ports():
        return render_template("local_network_ports.html")

    @app.get("/states")
    def supporting_states():
        return render_template("supporting_states.html")

    app.register_blueprint(api_bp)
    return app