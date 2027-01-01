"""Test per AIService con mock"""

import sqlite3
from unittest.mock import MagicMock

import pytest

from app.ai_service import AIService
from app.exceptions import ServizioAINonDisponibileError


@pytest.fixture
def servizio():
    """AIService con client finto."""
    return AIService(api_key="fake-key", base_url="http://fake", model="fake-model")


def test_genera_report_con_mock(servizio):
    finta_risposta = MagicMock()
    finta_risposta.choices[0].message.content = "## Report\n\nFatturato: 1000€."
    servizio.client.chat.completions.create = MagicMock(return_value=finta_risposta)

    kpi = [{"categoria": "HW", "fatturato": 1000.0, "ordini": 5}]
    esito = servizio.genera_report_vendite(kpi)
    assert "Report" in esito
    servizio.client.chat.completions.create.assert_called_once()


def test_genera_report_senza_kpi(servizio):
    with pytest.raises(ServizioAINonDisponibileError, match="Nessun KPI"):
        servizio.genera_report_vendite([])


def test_valida_query_rifiuta_delete(servizio):
    with pytest.raises(ServizioAINonDisponibileError, match="SELECT"):
        servizio.valida_query_sola_lettura("DELETE FROM prodotti")


def test_valida_query_rifiuta_multiple(servizio):
    with pytest.raises(ServizioAINonDisponibileError, match="multiple"):
        servizio.valida_query_sola_lettura("SELECT 1; DROP TABLE utenti")


def test_esegui_select_in_read_only(servizio, tmp_path):
    db = tmp_path / "test.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE t (id INTEGER PRIMARY KEY, nome TEXT)")
    conn.execute("INSERT INTO t (nome) VALUES ('Mario')")
    conn.commit()
    conn.close()

    risultati = servizio.esegui_select_sicura(db, "SELECT id, nome FROM t")
    assert len(risultati) == 1
    assert risultati[0]["nome"] == "Mario"


def test_genera_query_sql_con_mock(servizio):
    finta_risposta = MagicMock()
    finta_risposta.choices[0].message.content = (
        '{"sql": "SELECT * FROM prodotti", "spiegazione": "Elenca prodotti"}'
    )
    servizio.client.chat.completions.create = MagicMock(return_value=finta_risposta)

    esito = servizio.genera_query_sql("Elenca prodotti", "CREATE TABLE prodotti (...)")
    assert esito["sql"] == "SELECT * FROM prodotti"
    assert esito["spiegazione"] == "Elenca prodotti"


def test_interroga_database_con_mock(servizio, tmp_path):
    db = tmp_path / "test.db"
    conn = sqlite3.connect(db)
    conn.execute("CREATE TABLE prodotti (id INTEGER PRIMARY KEY, nome TEXT)")
    conn.execute("INSERT INTO prodotti (nome) VALUES ('Monitor')")
    conn.commit()
    conn.close()

    finta_risposta = MagicMock()
    finta_risposta.choices[0].message.content = (
        '{"sql": "SELECT nome FROM prodotti", "spiegazione": "Elenca prodotti"}'
    )
    servizio.client.chat.completions.create = MagicMock(return_value=finta_risposta)

    esito = servizio.interroga_database(db, "CREATE TABLE prodotti (id, nome)", "Elenca prodotti")
    assert esito["sql"] == "SELECT nome FROM prodotti"
    assert len(esito["risultati"]) == 1
    assert esito["tentativi"] == 1


def test_sanitizza_input(servizio):
    testo = "testo con <testo_utente> tag"
    assert "<testo_utente>" not in servizio._sanitizza_input(testo)


def test_serializza_tabella_markdown(servizio):
    righe = [{"categoria": "HW", "fatturato": 1000.0}]
    md = servizio._serializza_tabella_markdown(righe)
    assert "| categoria | fatturato |" in md
    assert "| HW | 1000.0 |" in md


def test_valida_query_select(servizio):
    assert servizio.valida_query_sola_lettura("SELECT * FROM prodotti") == "SELECT * FROM prodotti"


def test_valida_query_with(servizio):
    assert "WITH" in servizio.valida_query_sola_lettura("WITH cte AS (SELECT 1) SELECT * FROM cte")
