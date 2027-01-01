"""Test per le route main (dashboard, prodotti, ordini)."""


def _registra_e_login(client):
    """Helper: registra e logga un utente."""
    client.post(
        "/auth/registrazione",
        data={
            "nome": "Mario Rossi",
            "email": "mario@test.it",
            "password": "PasswordSicura2026!",
            "conferma_password": "PasswordSicura2026!",
        },
    )
    client.post(
        "/auth/login",
        data={
            "email": "mario@test.it",
            "password": "PasswordSicura2026!",
        },
    )


def test_dashboard(client):
    """GET /dashboard → 200."""
    _registra_e_login(client)
    resp = client.get("/dashboard")
    assert resp.status_code == 200


def test_prodotti_lista(client):
    """GET /prodotti → 200."""
    _registra_e_login(client)
    resp = client.get("/prodotti")
    assert resp.status_code == 200


def test_prodotto_nuovo_get(client):
    """GET /prodotti/nuovo → 200."""
    _registra_e_login(client)
    resp = client.get("/prodotti/nuovo")
    assert resp.status_code == 200


def test_prodotto_nuovo_post(client):
    """POST /prodotti/nuovo con dati validi → 302 (redirect)."""
    _registra_e_login(client)
    resp = client.post(
        "/prodotti/nuovo",
        data={
            "sku": "MON-27",
            "nome": "Monitor",
            "categoria": "HW",
            "prezzo": "249.90",
            "giacenza": "5",
        },
    )
    assert resp.status_code == 302


def test_prodotto_nuovo_post_sku_duplicato(client):
    """POST /prodotti/nuovo con SKU duplicato → 400."""
    _registra_e_login(client)
    client.post(
        "/prodotti/nuovo",
        data={
            "sku": "MON-27",
            "nome": "Monitor",
            "categoria": "HW",
            "prezzo": "249.90",
            "giacenza": "5",
        },
    )
    resp = client.post(
        "/prodotti/nuovo",
        data={
            "sku": "MON-27",
            "nome": "Altro",
            "categoria": "HW",
            "prezzo": "199.90",
            "giacenza": "3",
        },
    )
    assert resp.status_code == 400


def test_ordini_lista(client):
    """GET /ordini → 200."""
    _registra_e_login(client)
    resp = client.get("/ordini")
    assert resp.status_code == 200


def test_ordine_nuovo_get(client):
    """GET /ordini/nuovo → 200."""
    _registra_e_login(client)
    resp = client.get("/ordini/nuovo")
    assert resp.status_code == 200


def test_ordine_nuovo_post(client):
    """POST /ordini/nuovo con dati validi → 302."""
    _registra_e_login(client)
    # Créer un produit d'abord
    client.post(
        "/prodotti/nuovo",
        data={
            "sku": "MON-27",
            "nome": "Monitor",
            "categoria": "HW",
            "prezzo": "249.90",
            "giacenza": "5",
        },
    )
    resp = client.post(
        "/ordini/nuovo",
        data={
            "prodotto_id": "1",
            "quantita": "2",
        },
    )
    assert resp.status_code == 302
