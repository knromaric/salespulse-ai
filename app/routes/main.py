"""
Blueprint per la dashboard principale: prodotti e ordini.
"""

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from app.auth_utils import login_required
from app.exceptions import SkuDuplicatoError
from app.models import Ordine, Prodotto

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Pagina di benvenuto."""
    return render_template("main/index.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    """Dashboard dell'utente loggato."""
    prodotto_repo = current_app.config["PRODOTTO_REPO"]
    ordine_repo = current_app.config["ORDINE_REPO"]
    prodotti = prodotto_repo.elenca_per_utente(g.utente.id)
    ordini = ordine_repo.elenca_per_utente(g.utente.id)
    return render_template(
        "main/dashboard.html",
        prodotti=prodotti,
        ordini=ordini,
    )


# ------------------------------------------------------------------
# PRODOTTI (CRUD)
# ------------------------------------------------------------------


@main_bp.route("/prodotti")
@login_required
def prodotti_lista():
    """Lista prodotti dell'utente con filtro ?q=."""
    filtro = request.args.get("q", "").strip()
    repo = current_app.config["PRODOTTO_REPO"]
    prodotti = repo.elenca_per_utente(g.utente.id, filtro=filtro)
    return render_template("main/prodotti_lista.html", prodotti=prodotti, filtro=filtro)


@main_bp.route("/prodotti/nuovo", methods=["GET", "POST"])
@login_required
def prodotto_nuovo():
    """Crea un nuovo prodotto."""
    if request.method == "POST":
        try:
            prodotto = Prodotto(
                utente_id=g.utente.id,
                sku=request.form.get("sku", ""),
                nome=request.form.get("nome", ""),
                categoria=request.form.get("categoria", ""),
                prezzo=float(request.form.get("prezzo", "0")),
                giacenza=int(request.form.get("giacenza", "0")),
            )
            current_app.config["PRODOTTO_REPO"].aggiungi(prodotto)
            flash(f"Prodotto '{prodotto.nome}' salvato con ID #{prodotto.id}.", "success")
            return redirect(url_for("main.prodotti_lista"))
        except (ValueError, SkuDuplicatoError) as err:
            flash(str(err), "danger")
            return render_template("main/prodotto_form.html", dati_form=request.form), 400

    return render_template("main/prodotto_form.html", dati_form={})


@main_bp.route("/prodotti/<int:prodotto_id>/modifica", methods=["GET", "POST"])
@login_required
def prodotto_modifica(prodotto_id: int):
    """Modifica un prodotto esistente (solo se appartiene all'utente)."""
    repo = current_app.config["PRODOTTO_REPO"]
    prodotto = repo.trova_per_id_e_utente(prodotto_id, g.utente.id)
    if prodotto is None:
        abort(404)

    if request.method == "POST":
        try:
            prodotto.sku = request.form.get("sku", "").strip().upper()
            prodotto.nome = request.form.get("nome", "").strip()
            prodotto.categoria = request.form.get("categoria", "").strip()
            prodotto.prezzo = float(request.form.get("prezzo", "0"))
            prodotto.giacenza = int(request.form.get("giacenza", "0"))
            repo.aggiorna(prodotto)
            flash("Modifiche salvate con successo.", "success")
            return redirect(url_for("main.prodotti_lista"))
        except (ValueError, SkuDuplicatoError) as err:
            flash(str(err), "danger")
            return (
                render_template(
                    "main/prodotto_form.html",
                    prodotto=prodotto,
                    dati_form=request.form,
                ),
                400,
            )

    return render_template(
        "main/prodotto_form.html",
        prodotto=prodotto,
        dati_form=None,
    )


@main_bp.route("/prodotti/<int:prodotto_id>/elimina", methods=["POST"])
@login_required
def prodotto_elimina(prodotto_id: int):
    """Elimina un prodotto (solo se appartiene all'utente)."""
    repo = current_app.config["PRODOTTO_REPO"]
    eliminato = repo.elimina(prodotto_id, g.utente.id)
    if eliminato:
        flash("Prodotto eliminato dal database.", "warning")
    else:
        flash("Impossibile eliminare: prodotto non trovato.", "danger")
    return redirect(url_for("main.prodotti_lista"))


# ------------------------------------------------------------------
# ORDINI (CRUD)
# ------------------------------------------------------------------


@main_bp.route("/ordini")
@login_required
def ordini_lista():
    """Lista ordini dell'utente."""
    repo = current_app.config["ORDINE_REPO"]
    ordini = repo.elenca_per_utente(g.utente.id)
    return render_template("main/ordini_lista.html", ordini=ordini)


@main_bp.route("/ordini/nuovo", methods=["GET", "POST"])
@login_required
def ordine_nuovo():
    """Crea un nuovo ordine."""
    prodotto_repo = current_app.config["PRODOTTO_REPO"]
    prodotti = prodotto_repo.elenca_per_utente(g.utente.id)

    if request.method == "POST":
        try:
            prodotto_id = int(request.form.get("prodotto_id", "0"))
            quantita = int(request.form.get("quantita", "0"))
            prodotto = prodotto_repo.trova_per_id_e_utente(prodotto_id, g.utente.id)
            if prodotto is None:
                raise ValueError("Prodotto selezionato non valido.")

            ordine = Ordine(
                utente_id=g.utente.id,
                prodotto_id=prodotto.id,
                quantita=quantita,
                prezzo_unitario=prodotto.prezzo,
            )
            current_app.config["ORDINE_REPO"].aggiungi(ordine)
            flash(f"Ordine #{ordine.id} creato con successo.", "success")
            return redirect(url_for("main.ordini_lista"))
        except ValueError as err:
            flash(str(err), "danger")
            return (
                render_template(
                    "main/ordine_form.html",
                    prodotti=prodotti,
                    dati_form=request.form,
                ),
                400,
            )

    return render_template("main/ordine_form.html", prodotti=prodotti, dati_form={})


@main_bp.route("/ordini/<int:ordine_id>/elimina", methods=["POST"])
@login_required
def ordine_elimina(ordine_id: int):
    """Elimina un ordine (solo se appartiene all'utente)."""
    repo = current_app.config["ORDINE_REPO"]
    eliminato = repo.elimina(ordine_id, g.utente.id)
    if eliminato:
        flash("Ordine eliminato.", "warning")
    else:
        flash("Impossibile eliminare: ordine non trovato.", "danger")
    return redirect(url_for("main.ordini_lista"))
