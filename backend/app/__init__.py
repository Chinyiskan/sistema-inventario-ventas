"""Factory principal de la aplicación Flask."""

import logging

from flask import Flask, jsonify
from flask_cors import CORS

from app.config import Config
from app.extensions import db
from app.routes.auth_routes import auth_bp
from app.routes.product_routes import product_bp
from app.routes.inventory_routes import inventory_bp
from app.routes.sale_routes import sale_bp
from app.routes.report_routes import report_bp


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    if not app.config.get("TESTING") and app.config["SECRET_KEY"].startswith("dev-secret"):
        logging.getLogger(__name__).warning(
            "Usando SECRET_KEY de desarrollo. Define SECRET_KEY en el entorno antes de desplegar."
        )

    CORS(app, resources={r"/api/*": {"origins": "*"}})
    db.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(product_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(sale_bp)
    app.register_blueprint(report_bp)

    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "sistema-inventario-ventas"}), 200

    return app
