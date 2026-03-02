"""Flask application factory."""

from flask import Flask

from app.routes import bp


def create_app() -> Flask:
    """Create Flask app and register routes."""
    app = Flask(__name__)
    app.register_blueprint(bp)
    return app
