"""Blueprint per autenticazione (login, registrazione, logout)"""

from flask import Blueprint

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/")
def index():
    return "<h1>PLACEHOLDER: verifica se Auth Blueprint funziona. </h1>"
