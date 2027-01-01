"""Test per le route Flask (auth, main, ai)."""


def _registra_e_login(client):
    """Helper: registra e logga un utente."""
    client.post(
        "/auth/registrazione",
        data={
            "nome": "Valentino Rossi",
            "email": "valentino@test.it",
            "password": "PasswordSicura2026!",
            "conferma_password": "PasswordSicura2026!",
        },
    )
    client.post(
        "/auth/login",
        data={
            "email": "valentino@test.it",
            "password": "PasswordSicura2026!",
        },
    )


def test_dashboard_richiede_login(client):
    """Senza login, /dashboard redirige a /auth/login."""
    resp = client.get("/dashboard", follow_redirects=False)
    assert resp.status_code == 302
    assert "/auth/login" in resp.headers["Location"]


def test_registrazione_e_login(client):
    """Flusso completo: registrazione + login + dashboard."""
    _registra_e_login(client)
    resp = client.get("/dashboard")
    assert resp.status_code == 200


def test_crea_prodotto(client):
    """Crea un prodotto e lo vede nella lista."""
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
    resp = client.get("/prodotti")
    assert "Monitor" in resp.get_data(as_text=True)


def test_anti_idor_prodotto(client):
    """Utente 2 non vede il prodotto di Utente 1."""
    # Utente 1 crea prodotto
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
    # Logout
    client.post("/auth/logout")
    # Utente 2 si registra
    client.post(
        "/auth/registrazione",
        data={
            "nome": "Luca Bianchi",
            "email": "luca@test.it",
            "password": "PasswordSicura2026!",
            "conferma_password": "PasswordSicura2026!",
        },
    )
    client.post("/auth/login", data={"email": "luca@test.it", "password": "PasswordSicura2026!"})
    # Utente 2 non vede il prodotto di Utente 1
    resp = client.get("/prodotti")
    assert "Monitor" not in resp.get_data(as_text=True)
