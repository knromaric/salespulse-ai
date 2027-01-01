"""Test per i Repository (CRUD + anti-IDOR)."""

import pytest

from app.exceptions import EmailGiaRegistrataError, SkuDuplicatoError
from app.models import Prodotto, Utente


def _crea_utente(repo, email="valentino@test.it"):
    """Helper: crea un utente e lo registra."""
    return repo.registra(Utente(nome="valentino", email=email, password_hash="hash"))


class TestUtenteRepository:
    """Test per UtenteRepository."""

    def test_registra_e_trova(self, utente_repo):
        u = _crea_utente(utente_repo)
        assert u.id == 1
        trovato = utente_repo.trova_per_email("VALENTINO@TEST.IT")
        assert trovato is not None
        # assert trovato.nome == "Mario"

    def test_email_duplicata(self, utente_repo):
        _crea_utente(utente_repo)
        with pytest.raises(EmailGiaRegistrataError):
            _crea_utente(utente_repo, email="valentino@test.it")


class TestProdottoRepository:
    """Test per ProdottoRepository."""

    def test_aggiungi_prodotto(self, utente_repo, prodotto_repo):
        u = _crea_utente(utente_repo)
        p = Prodotto(
            utente_id=u.id,
            sku="MON-27",
            nome="Monitor",
            categoria="HW",
            prezzo=249.90,
            giacenza=5,
        )
        salvato = prodotto_repo.aggiungi(p)
        assert salvato.id == 1

    def test_sku_duplicato(self, utente_repo, prodotto_repo):
        u = _crea_utente(utente_repo)
        p1 = Prodotto(utente_id=u.id, sku="MON-27", nome="A", categoria="HW", prezzo=10, giacenza=1)
        prodotto_repo.aggiungi(p1)
        p2 = Prodotto(utente_id=u.id, sku="MON-27", nome="B", categoria="HW", prezzo=20, giacenza=2)
        with pytest.raises(SkuDuplicatoError):
            prodotto_repo.aggiungi(p2)

    def test_anti_idor(self, utente_repo, prodotto_repo):
        """Utente 2 NON vede il prodotto di Utente 1."""
        u1 = _crea_utente(utente_repo, email="u1@test.it")
        u2 = _crea_utente(utente_repo, email="u2@test.it")
        p = Prodotto(utente_id=u1.id, sku="SKU-1", nome="X", categoria="HW", prezzo=10, giacenza=1)
        prodotto_repo.aggiungi(p)

        assert prodotto_repo.trova_per_id_e_utente(p.id, u1.id) is not None
        assert prodotto_repo.trova_per_id_e_utente(p.id, u2.id) is None  # anti-IDOR


class TestOrdineRepository:
    """Test per OrdineRepository."""

    def test_aggiungi_ordine(self, utente_repo, prodotto_repo, ordine_repo):
        from app.models import Ordine

        u = _crea_utente(utente_repo)
        p = Prodotto(
            utente_id=u.id, sku="MON-27", nome="Monitor", categoria="HW", prezzo=249.90, giacenza=5
        )
        prodotto_repo.aggiungi(p)

        o = Ordine(utente_id=u.id, prodotto_id=p.id, quantita=2, prezzo_unitario=249.90)
        salvato = ordine_repo.aggiungi(o)
        assert salvato.id == 1

    def test_elenca_ordini(self, utente_repo, prodotto_repo, ordine_repo):
        from app.models import Ordine

        u = _crea_utente(utente_repo)
        p = Prodotto(
            utente_id=u.id, sku="MON-27", nome="Monitor", categoria="HW", prezzo=249.90, giacenza=5
        )
        prodotto_repo.aggiungi(p)
        o = Ordine(utente_id=u.id, prodotto_id=p.id, quantita=2, prezzo_unitario=249.90)
        ordine_repo.aggiungi(o)

        ordini = ordine_repo.elenca_per_utente(u.id)
        assert len(ordini) == 1

    def test_elimina_ordine(self, utente_repo, prodotto_repo, ordine_repo):
        from app.models import Ordine

        u = _crea_utente(utente_repo)
        p = Prodotto(
            utente_id=u.id, sku="MON-27", nome="Monitor", categoria="HW", prezzo=249.90, giacenza=5
        )
        prodotto_repo.aggiungi(p)
        o = Ordine(utente_id=u.id, prodotto_id=p.id, quantita=2, prezzo_unitario=249.90)
        ordine_repo.aggiungi(o)

        assert ordine_repo.elimina(o.id, u.id) is True
        assert ordine_repo.elenca_per_utente(u.id) == []
