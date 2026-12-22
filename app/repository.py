"""
Repository per l'accesso a SQLite.
Ogni metodo filtra per utente_id (anti-IDOR) e usa query parametrizzate.
"""

import sqlite3
from pathlib import Path

from app.exceptions import (
    EmailGiaRegistrataError,
    RisorsaNonTrovataError,
    SkuDuplicatoError,
)
from app.models import Ordine, Prodotto, Utente


class UtenteRepository:
    """Repository per la tabella utenti."""

    def __init__(self, db_path: Path | str):
        self.db_path = Path(db_path)
        self._inizializza_tabella()

    def _connetti(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _inizializza_tabella(self) -> None:
        sql = """
        CREATE TABLE IF NOT EXISTS utenti (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            creato_il TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
        with self._connetti() as conn:
            conn.execute(sql)

    def registra(self, utente: Utente) -> Utente:
        sql = "INSERT INTO utenti (nome, email, password_hash) VALUES (?, ?, ?)"
        try:
            with self._connetti() as conn:
                cur = conn.execute(sql, (utente.nome, utente.email, utente.password_hash))
                utente.id = cur.lastrowid
            return utente
        except sqlite3.IntegrityError as err:
            raise EmailGiaRegistrataError(f"L'email '{utente.email}' è già registrata.") from err

    def trova_per_email(self, email: str) -> Utente | None:
        sql = "SELECT id, nome, email, password_hash FROM utenti WHERE email = ?"
        with self._connetti() as conn:
            row = conn.execute(sql, (email.strip().lower(),)).fetchone()
        if row is None:
            return None
        return Utente(
            id=row["id"],
            nome=row["nome"],
            email=row["email"],
            password_hash=row["password_hash"],
        )

    def trova_per_id(self, utente_id: int) -> Utente | None:
        sql = "SELECT id, nome, email, password_hash FROM utenti WHERE id = ?"
        with self._connetti() as conn:
            row = conn.execute(sql, (utente_id,)).fetchone()
        if row is None:
            return None
        return Utente(
            id=row["id"],
            nome=row["nome"],
            email=row["email"],
            password_hash=row["password_hash"],
        )


class ProdottoRepository:
    """Repository per la tabella prodotti. Tutte le query filtrano per utente_id."""

    def __init__(self, db_path: Path | str):
        self.db_path = Path(db_path)
        self._inizializza_tabella()

    def _connetti(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _inizializza_tabella(self) -> None:
        sql = """
        CREATE TABLE IF NOT EXISTS prodotti (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            utente_id INTEGER NOT NULL,
            sku TEXT NOT NULL,
            nome TEXT NOT NULL,
            categoria TEXT NOT NULL,
            prezzo REAL NOT NULL CHECK (prezzo > 0),
            giacenza INTEGER NOT NULL DEFAULT 0 CHECK (giacenza >= 0),
            creato_il TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (utente_id) REFERENCES utenti(id) ON DELETE CASCADE,
            UNIQUE (utente_id, sku)
        );
        """
        with self._connetti() as conn:
            conn.execute(sql)

    def _row_to_prodotto(self, row: sqlite3.Row) -> Prodotto:
        return Prodotto(
            id=row["id"],
            utente_id=row["utente_id"],
            sku=row["sku"],
            nome=row["nome"],
            categoria=row["categoria"],
            prezzo=row["prezzo"],
            giacenza=row["giacenza"],
        )

    def aggiungi(self, prodotto: Prodotto) -> Prodotto:
        sql = """
        INSERT INTO prodotti (utente_id, sku, nome, categoria, prezzo, giacenza)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        try:
            with self._connetti() as conn:
                cur = conn.execute(
                    sql,
                    (
                        prodotto.utente_id,
                        prodotto.sku,
                        prodotto.nome,
                        prodotto.categoria,
                        prodotto.prezzo,
                        prodotto.giacenza,
                    ),
                )
                prodotto.id = cur.lastrowid
            return prodotto
        except sqlite3.IntegrityError as err:
            raise SkuDuplicatoError(
                f"Lo SKU '{prodotto.sku}' è già presente nel catalogo."
            ) from err

    def trova_per_id_e_utente(self, prodotto_id: int, utente_id: int) -> Prodotto | None:
        sql = """
        SELECT id, utente_id, sku, nome, categoria, prezzo, giacenza
        FROM prodotti
        WHERE id = ? AND utente_id = ?
        """
        with self._connetti() as conn:
            row = conn.execute(sql, (prodotto_id, utente_id)).fetchone()
        return self._row_to_prodotto(row) if row else None

    def elenca_per_utente(self, utente_id: int, filtro: str = "") -> list[Prodotto]:
        if filtro:
            sql = """
            SELECT id, utente_id, sku, nome, categoria, prezzo, giacenza
            FROM prodotti
            WHERE utente_id = ? AND (nome LIKE ? OR sku LIKE ?)
            ORDER BY nome ASC
            """
            like = f"%{filtro}%"
            params: tuple = (utente_id, like, like)
        else:
            sql = """
            SELECT id, utente_id, sku, nome, categoria, prezzo, giacenza
            FROM prodotti
            WHERE utente_id = ?
            ORDER BY nome ASC
            """
            params = (utente_id,)
        with self._connetti() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._row_to_prodotto(r) for r in rows]

    def aggiorna(self, prodotto: Prodotto) -> bool:
        if prodotto.id is None:
            raise ValueError("Impossibile aggiornare un prodotto senza ID.")
        sql = """
        UPDATE prodotti
        SET sku = ?, nome = ?, categoria = ?, prezzo = ?, giacenza = ?
        WHERE id = ? AND utente_id = ?
        """
        try:
            with self._connetti() as conn:
                cur = conn.execute(
                    sql,
                    (
                        prodotto.sku,
                        prodotto.nome,
                        prodotto.categoria,
                        prodotto.prezzo,
                        prodotto.giacenza,
                        prodotto.id,
                        prodotto.utente_id,
                    ),
                )
                return cur.rowcount > 0
        except sqlite3.IntegrityError as err:
            raise SkuDuplicatoError(
                f"Lo SKU '{prodotto.sku}' è già presente nel catalogo."
            ) from err

    def elimina(self, prodotto_id: int, utente_id: int) -> bool:
        sql = "DELETE FROM prodotti WHERE id = ? AND utente_id = ?"
        try:
            with self._connetti() as conn:
                cur = conn.execute(sql, (prodotto_id, utente_id))
                return cur.rowcount > 0
        except sqlite3.IntegrityError as err:
            raise RisorsaNonTrovataError(
                "Impossibile eliminare: il prodotto ha ordini collegati."
            ) from err


class OrdineRepository:
    """Repository per la tabella ordini. Tutte le query filtrano per utente_id."""

    def __init__(self, db_path: Path | str):
        self.db_path = Path(db_path)
        self._inizializza_tabella()

    def _connetti(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _inizializza_tabella(self) -> None:
        sql = """
        CREATE TABLE IF NOT EXISTS ordini (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            utente_id INTEGER NOT NULL,
            prodotto_id INTEGER NOT NULL,
            quantita INTEGER NOT NULL CHECK (quantita > 0),
            prezzo_unitario REAL NOT NULL CHECK (prezzo_unitario > 0),
            data_ordine TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            stato TEXT NOT NULL DEFAULT 'PAGATO'
                CHECK (stato IN ('PAGATO', 'SPEDITO', 'CONSEGNATO', 'ANNULLATO')),
            FOREIGN KEY (utente_id) REFERENCES utenti(id) ON DELETE CASCADE,
            FOREIGN KEY (prodotto_id) REFERENCES prodotti(id) ON DELETE RESTRICT
        );
        """
        with self._connetti() as conn:
            conn.execute(sql)

    def _row_to_ordine(self, row: sqlite3.Row) -> Ordine:
        return Ordine(
            id=row["id"],
            utente_id=row["utente_id"],
            prodotto_id=row["prodotto_id"],
            quantita=row["quantita"],
            prezzo_unitario=row["prezzo_unitario"],
            data_ordine=row["data_ordine"],
            stato=row["stato"],
        )

    def aggiungi(self, ordine: Ordine) -> Ordine:
        sql = """
        INSERT INTO ordini (utente_id, prodotto_id, quantita, prezzo_unitario, stato)
        VALUES (?, ?, ?, ?, ?)
        """
        with self._connetti() as conn:
            cur = conn.execute(
                sql,
                (
                    ordine.utente_id,
                    ordine.prodotto_id,
                    ordine.quantita,
                    ordine.prezzo_unitario,
                    ordine.stato,
                ),
            )
            ordine.id = cur.lastrowid
        return ordine

    def elenca_per_utente(self, utente_id: int) -> list[Ordine]:
        sql = """
        SELECT id, utente_id, prodotto_id, quantita, prezzo_unitario, data_ordine, stato
        FROM ordini
        WHERE utente_id = ?
        ORDER BY data_ordine DESC, id DESC
        """
        with self._connetti() as conn:
            rows = conn.execute(sql, (utente_id,)).fetchall()
        return [self._row_to_ordine(r) for r in rows]

    def elimina(self, ordine_id: int, utente_id: int) -> bool:
        sql = "DELETE FROM ordini WHERE id = ? AND utente_id = ?"
        with self._connetti() as conn:
            cur = conn.execute(sql, (ordine_id, utente_id))
            return cur.rowcount > 0
