"""Blueprint per le funzionalità AI (Text-to-SQL, reports)."""

from flask import Blueprint

ai_bp = Blueprint("ai", __name__, url_prefix="/ai")


@ai_bp.route("/")
def index():
    return "<h1>Placeholder: verificare se AI Blueprint funziona!</h1>"
