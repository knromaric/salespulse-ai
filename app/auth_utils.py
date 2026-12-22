"""
Utility per l'autenticazione.
Contiene solo il decoratore @login_required.
"""

from functools import wraps

from flask import flash, redirect, request, session, url_for


def login_required(vista_funzione):
    """
    Decoratore: richiede che l'utente sia loggato.
    Se non loggato, redirigi al login con parametro next.
    """

    @wraps(vista_funzione)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Devi effettuare l'accesso per visualizzare questa pagina.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return vista_funzione(*args, **kwargs)

    return wrapper
