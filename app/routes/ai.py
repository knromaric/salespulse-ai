"""
Blueprint per le funzionalità AI: Text-to-SQL e report.
"""

from flask import Blueprint, current_app, flash, g, render_template, request

from app.auth_utils import login_required
from app.db_utils import estrai_schema_ddl
from app.exceptions import ServizioAINonDisponibileError

ai_bp = Blueprint("ai", __name__, url_prefix="/ai")


@ai_bp.route("/interroga", methods=["GET", "POST"])
@login_required
def interroga():
    """Text-to-SQL: domanda in linguaggio naturale -> query SQL -> risultati."""
    risultati = None
    domanda = ""
    if request.method == "POST":
        domanda = request.form.get("domanda", "").strip()
        if not domanda:
            flash("Inserisci una domanda.", "warning")
            return render_template("ai/interroga.html", domanda=domanda), 400

        try:
            ai = current_app.config["AI_SERVICE"]
            schema = estrai_schema_ddl(current_app.config["DB_PATH"])
            schema_completo = (
                f"{schema}\n\n"
                f"-- Nota: l'utente corrente ha id = {g.utente.id}. "
                f"Filtra sempre per utente_id = {g.utente.id} nelle tabelle che lo contengono"
            )
            risultati = ai.interroga_database(
                db_path=current_app.config["DB_PATH"],
                schema_ddl=schema_completo,
                domanda=domanda,
            )
        except ServizioAINonDisponibileError as err:
            flash(str(err), "danger")
            return render_template("ai/interroga.html", domanda=domanda), 503

    return render_template("ai/interroga.html", domanda=domanda, risultati=risultati)


@ai_bp.route("/report", methods=["GET", "POST"])
@login_required
def report():
    """Genera un report vendite a partire dai KPI dell'utente."""
    report_md = None
    if request.method == "POST":
        try:
            kpi = _estrai_kpi_vendite(g.utente.id)
            ai = current_app.config["AI_SERVICE"]
            report_md = ai.genera_report_vendite(kpi)
        except ServizioAINonDisponibileError as err:
            flash(str(err), "danger")
            return render_template("ai/report.html", report_md=report_md), 503

    return render_template("ai/report.html", report_md=report_md)


def _estrai_kpi_vendite(utente_id: int) -> list[dict]:
    """Estrae KPI aggregati per l'utente dal database."""
    import sqlite3

    conn = sqlite3.connect(current_app.config["DB_PATH"])
    conn.row_factory = sqlite3.Row
    try:
        sql = """
        SELECT
            p.categoria,
            COUNT(o.id) AS num_ordini,
            COALESCE(SUM(o.quantita), 0) AS unita_vendute,
            ROUND(COALESCE(SUM(o.quantita * o.prezzo_unitario), 0), 2) AS fatturato
        FROM prodotti p
        LEFT JOIN ordini o ON p.id = o.prodotto_id AND o.utente_id = ?
        WHERE p.utente_id = ?
        GROUP BY p.categoria
        ORDER BY fatturato DESC;
        """
        rows = conn.execute(sql, (utente_id, utente_id)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
