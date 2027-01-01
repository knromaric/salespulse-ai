"""Test per db_utils (introspezione schema)."""

import sqlite3

import pytest

from app.db_utils import elenca_tabelle, estrai_schema_ddl
from app.repository import ProdottoRepository, UtenteRepository


@pytest.fixture
def db_con_schema(tmp_path):
    db = tmp_path / "test.db"
    UtenteRepository(db)
    ProdottoRepository(db)
    return db


def test_estrai_schema_ddl(db_con_schema):
    schema = estrai_schema_ddl(db_con_schema)
    assert "CREATE TABLE" in schema
    assert "utenti" in schema
    assert "prodotti" in schema


def test_elenca_tabelle(db_con_schema):
    tabelle = elenca_tabelle(db_con_schema)
    assert "utenti" in tabelle
    assert "prodotti" in tabelle
    assert "sqlite_sequence" not in tabelle


def test_estrai_schema_su_db_vuoto(tmp_path):
    db_vuoto = tmp_path / "vuoto.db"
    sqlite3.connect(db_vuoto).close()
    schema = estrai_schema_ddl(db_vuoto)
    assert schema == ""
