"""Fixtures pytest"""

import pytest

from app import create_app


@pytest.fixture
def client(tmp_path):
    """Crea un 'client' di test Flask con database temporaneo"""
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "DB_PATH": tmp_path / "tesd.db",
            "UPLOAD_FOLDER": tmp_path / "uploads",
        }
    )
    with app.test_client() as test_client:
        yield test_client
