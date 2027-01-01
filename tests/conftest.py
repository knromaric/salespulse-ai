"""Fixtures pytest condivise per tutti i test"""

import pytest

from app import create_app


@pytest.fixture
def app(tmp_path):
    """Crea un 'client' di test Flask con database temporaneo"""
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "DB_PATH": tmp_path / "test.db",
            "UPLOAD_FOLDER": tmp_path / "uploads",
            "AI_API_KEY": "test-key",
            "AI_BASE_URL": "http://fake",
            "AI_MODEL": "fake-model",
        }
    )

    yield application


@pytest.fixture
def client(app):
    """Crea un test client Flask (simula un browser)"""
    return app.test_client()


@pytest.fixture
def utente_repo(app):
    """Repository utenti configurati sul DB di test"""
    return app.config["UTENTE_REPO"]


@pytest.fixture
def prodotto_repo(app):
    """Repository prodotti configurato sul DB id test"""
    return app.config["PRODOTTO_REPO"]


@pytest.fixture
def ordine_repo(app):
    """Repository ordini configurato sul DB di test."""
    return app.config["ORDINE_REPO"]


@pytest.fixture
def ai_service(app):
    """AIService configurato per i test (senza chiamate reali)."""
    return app.config["AI_SERVICE"]


@pytest.fixture
def utente_loggato(client, utente_repo):
    """
    Crea un utente, lo logga e restituisce i suoi dati.
    Utile per testare le route prottete
    """
    utente_repo.registra(...)  # da completare
    return {"email": "test@test.it", "password": "PasswordSicura2026!"}
