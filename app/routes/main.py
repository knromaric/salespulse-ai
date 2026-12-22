"""Blueprint per il Dashboard principale"""

from flask import Blueprint

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    return "<h1>SalesPulse AI. verica se main Blueprint funziona.</h1>"
