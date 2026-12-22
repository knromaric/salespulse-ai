"""
Blueprint per l'autenticazione: registrazione, login, logout.
"""

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from app.exceptions import EmailGiaRegistrataError
from app.models import Utente

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/registrazione", methods=["GET", "POST"])
def registrazione():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        conferma = request.form.get("conferma_password", "")

        if len(nome) < 2 or "@" not in email or len(password) < 8 or password != conferma:
            flash(
                "Controlla i dati: nome (≥2), email valida, password (≥8) e conferma identica.",
                "danger",
            )
            return render_template("auth/registrazione.html", dati_form=request.form), 400

        try:
            nuovo = Utente(
                nome=nome,
                email=email,
                password_hash=generate_password_hash(password),
            )
            current_app.config["UTENTE_REPO"].registra(nuovo)
            flash("Registrazione completata! Ora puoi effettuare l'accesso.", "success")
            return redirect(url_for("auth.login"))
        except EmailGiaRegistrataError as err:
            flash(str(err), "danger")
            return render_template("auth/registrazione.html", dati_form=request.form), 409

    return render_template("auth/registrazione.html", dati_form={})


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        utente = current_app.config["UTENTE_REPO"].trova_per_email(email)

        if utente is None or not check_password_hash(utente.password_hash, password):
            flash("Email o password non validi.", "danger")
            return render_template("auth/login.html", email_inserita=email), 401

        session.clear()
        session["user_id"] = utente.id
        flash(f"Bentornato, {utente.nome}!", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("auth/login.html", email_inserita="")


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("Disconnessione effettuata con successo.", "info")
    return redirect(url_for("auth.login"))
