"""
Application Factory per SalesPulse AI.
configura Flask, carica l'ambiente e registra i Blueprints
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask


def create_app(test_config: dict | None = None) -> Flask:
    """
    Crea e configura un instanza dell'applicazione Flask.
    Accetta una configurazione di test per pytest.
    """

    load_dotenv()

    base_dir = Path(__file__).resolve().parent.parent

    app = Flask(
        __name__,
        template_folder=str(base_dir / "templates"),
        static_folder=str(base_dir / "static"),
    )

    # configurazione di default (development)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("FLASK_SECRET_KEY", "dev-secret-key"),
        DB_PATH=base_dir / os.getenv("DB_PATH", "data/salespulse.db"),
        UPLOAD_FOLDER=base_dir / "uploads",
        MAX_CONTENT_LENGTH=2 * 1024 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        AI_PROVIDER=os.getenv("AI_PROVIDER", "ollama"),
        AI_API_KEY=os.getenv("AI_API_KEY", "ollama"),
        AI_BASE_URL=os.getenv("AI_BASE_URL", "http://localhost:11434/v1"),
        AI_MODEL=os.getenv("AI_MODEL", "qwen3:4b"),
    )

    if test_config is not None:
        app.config.from_mapping(test_config)

    # registra i Blueprints
    from app.routes.ai import ai_bp
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(ai_bp)

    # crea le cartelle necessarie se non esistono
    Path(app.config["DB_PATH"]).parent.mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    return app
