-- SalesPulse AI — Schema Relazionale SQLite
-- Versione: 1.0
-- Data: 19-12-2026

PRAGMA foreign_keys = ON;

-- ============================================================
-- TABELLA: utenti
-- ============================================================
CREATE TABLE IF NOT EXISTS utenti (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    creato_il TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================
-- TABELLA: prodotti
-- ============================================================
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

-- ============================================================
-- TABELLA: ordini
-- ============================================================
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

