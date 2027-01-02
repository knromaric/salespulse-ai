"""
Application Factory per SalesPulse AI.
configura Flask, carica l'ambiente e registra i Blueprints
"""

import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, g, session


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
        AI_MODEL=os.getenv("AI_MODEL", "gemma3:1b"),
    )

    if test_config is not None:
        app.config.from_mapping(test_config)

    # --- CRÉER LE DOSSIER DE LA DB ---
    db_path = Path(app.config["DB_PATH"])
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Inizializza i Repository e AIService come attributi di app
    from app.ai_service import AIService
    from app.repository import OrdineRepository, ProdottoRepository, UtenteRepository

    app.config["UTENTE_REPO"] = UtenteRepository(app.config["DB_PATH"])
    app.config["PRODOTTO_REPO"] = ProdottoRepository(app.config["DB_PATH"])
    app.config["ORDINE_REPO"] = OrdineRepository(app.config["DB_PATH"])
    app.config["AI_SERVICE"] = AIService(
        api_key=app.config["AI_API_KEY"],
        base_url=app.config["AI_BASE_URL"],
        model=app.config["AI_MODEL"],
    )

    # @app.before_request : carica l'utente loggato in g.utente
    @app.before_request
    def carica_utente_loggato():
        """Carica l'utente corrente in g.utente prima di ogni richiesta."""
        user_id = session.get("user_id")
        if user_id is not None:
            g.utente = app.config["UTENTE_REPO"].trova_per_id(user_id)
        else:
            g.utente = None

    # @app.context_processor : inietta utente_corrente nei template
    @app.context_processor
    def inietta_utente_nei_template():
        """Rende utente_corrente disponibile in tutti i template Jinja2."""
        return {"utente_corrente": g.get("utente")}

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
