"""Test per verificare che la struttura de l'app funziona."""


def test_home_page_risponde(client):
    """La home page deve rispondere 200"""
    risposta = client.get("/")
    assert risposta.status_code == 200
    assert "SalesPulse AI" in risposta.get_data(as_text=True)


def test_blueprint_auth_risponde(client):
    """Il blueprint auth deve rispondere 200."""
    risposta = client.get("/auth/")
    assert risposta.status_code == 200


def test_blueprint_ai_risponde(client):
    """Il blueprint ai deve rispondere 200"""
    risposta = client.get("/ai/")
    assert risposta.status_code == 200


def test_rotta_inesistente_404(client):
    """Una rotta inesistente deve restituire 404."""
    risposta = client.get("/pagina-inesistente")
    assert risposta.status_code == 404
