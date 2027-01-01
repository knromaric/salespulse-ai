"""Test per i modelli di dominio."""

import pytest

from app.models import Ordine, Prodotto, Utente


class TestUtente:
    """Test per la classe Utente"""

    def test_utente_valido(self):
        u = Utente(nome="Valentino Rossi", email="Valentino@Test.IT", password_hash="hash")
        assert u.nome == "Valentino Rossi"
        assert u.email == "valentino@test.it"  # normalizzato
        assert u.id is None

    def test_utente_nome_troppo_corto(self):
        with pytest.raises(ValueError, match="nome"):
            Utente(nome="A", email="a@test.it", password_hash="hash")

    def test_utente_email_non_valida(self):
        with pytest.raises(ValueError, match="email"):
            Utente(nome="Mario", email="nonvalida", password_hash="hash")


class TestProdotto:
    """Test per la classe Prodotto."""

    def test_prodotto_valido(self):
        p = Prodotto(
            utente_id=1,
            sku="mon-27",
            nome="Monitor",
            categoria="Hardware",
            prezzo=249.90,
            giacenza=5,
        )
        assert p.sku == "MON-27"  # normalizzato in maiuscolo
        assert p.prezzo == 249.90
        assert p.id is None

    def test_prodotto_prezzo_negativo(self):
        with pytest.raises(ValueError, match="prezzo"):
            Prodotto(utente_id=1, sku="X", nome="X", categoria="X", prezzo=-1)

    def test_prodotto_giacenza_negativa(self):
        with pytest.raises(ValueError, match="giacenza"):
            Prodotto(utente_id=1, sku="X", nome="X", categoria="X", prezzo=10, giacenza=-1)


class TestOrdine:
    """Test per la classe Ordine."""

    def test_ordine_valido(self):
        o = Ordine(utente_id=1, prodotto_id=1, quantita=3, prezzo_unitario=10.0)
        assert o.totale == 30.0
        assert o.stato == "PAGATO"

    def test_ordine_stato_non_valido(self):
        with pytest.raises(ValueError, match="Stato"):
            Ordine(utente_id=1, prodotto_id=1, quantita=1, prezzo_unitario=10.0, stato="INCONNU")

    def test_ordine_quantita_zero(self):
        with pytest.raises(ValueError, match="quantità"):
            Ordine(utente_id=1, prodotto_id=1, quantita=0, prezzo_unitario=10.0)
