# SalesPulse AI — Specifiche Funzionali

## Obiettivo del progetto

SalesPulse AI è una web application per la gestione di un catalogo prodotti
e degli ordini di un piccolo esercizio commerciale. Permette all'utente
autenticato di gestire prodotti, registrare ordini e ottenere analisi
commerciali generate dall'AI (Text-to-SQL e report).

## Attori

- **Utente registrato**: gestisce il proprio catalogo e i propri ordini.
- **Amministratore** (futuro): gestisce gli utenti (non implementato in questo sprint).

## User Stories

### US-01 — Registrazione e Login

**Come** nuovo utente,
**voglio** registrarmi con nome, email e password, e poi effettuare il login,
**al fine di** accedere a un'area personale protetta con i miei dati.

**Criteri di accettazione:**
- La registrazione richiede nome (≥ 2 caratteri), email valida, password (≥ 8 caratteri).
- L'email deve essere unica: un secondo tentativo con la stessa email restituisce errore.
- Dopo il login, l'utente vede solo i propri prodotti e i propri ordini.
- Il logout avviene tramite POST e termina la sessione.

### US-02 — Gestione Catalogo Prodotti

**Come** utente registrato,
**voglio** creare, visualizzare, modificare ed eliminare i miei prodotti,
**al fine di** mantenere aggiornato il catalogo.

**Criteri di accettazione:**
- Ogni prodotto ha: SKU (univoco per utente), nome, categoria, prezzo (> 0), giacenza (≥ 0).
- La lista prodotti mostra solo i prodotti dell'utente loggato.
- La ricerca per nome o SKU è disponibile tramite parametro `?q=`.
- Un prodotto non può essere eliminato se ha ordini collegati (ON DELETE RESTRICT).

### US-03 — Registrazione Ordini

**Come** utente registrato,
**voglio** registrare un ordine scegliendo un prodotto e una quantità,
**al fine di** tenere traccia delle vendite.

**Criteri di accettazione:**
- Un ordine ha: prodotto, quantità (> 0), prezzo unitario, data, stato.
- Lo stato è uno tra: `PAGATO`, `SPEDITO`, `CONSEGNATO`, `ANNULLATO`.
- La registrazione di un ordine scala la giacenza del prodotto.
- Il totale dell'ordine è calcolato come `quantità × prezzo_unitario`.

### US-04 — Analisi Commerciale con AI

**Come** utente registrato,
**voglio** fare una domanda in linguaggio naturale sui miei dati (es. "Quali sono i 5 prodotti più venduti?"),
**al fine di** ottenere una risposta senza scrivere SQL.

**Criteri di accettazione:**
- L'app genera una query SQL `SELECT` valida basata sullo schema.
- L'app esegue la query in sola lettura e restituisce i risultati.
- L'app mostra la query generata e una spiegazione.
- Se l'AI genera una query non valida, l'app riprova (max 3 tentativi).

### US-05 — Report Direzionale

**Come** utente registrato,
**voglio** generare un report Markdown con i KPI delle vendite,
**al fine di** condividerlo con il team.

**Criteri di accettazione:**
- Il report include: fatturato totale, numero ordini, prodotto più venduto.
- Il report è generato dall'AI a partire da KPI pre-aggregati da SQLite.
- Il report è scaricabile come file `.md`.

## Schema Relazionale `db/schema.sql`

### Tabella `utenti`

| Colonna | Tipo | Vincoli |
|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `nome` | TEXT | NOT NULL |
| `email` | TEXT | NOT NULL UNIQUE |
| `password_hash` | TEXT | NOT NULL |
| `creato_il` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |

### Tabella `prodotti`

| Colonna | Tipo | Vincoli |
|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `utente_id` | INTEGER | NOT NULL, FOREIGN KEY → `utenti(id)` ON DELETE CASCADE |
| `sku` | TEXT | NOT NULL |
| `nome` | TEXT | NOT NULL |
| `categoria` | TEXT | NOT NULL |
| `prezzo` | REAL | NOT NULL CHECK (prezzo > 0) |
| `giacenza` | INTEGER | NOT NULL DEFAULT 0 CHECK (giacenza >= 0) |
| `creato_il` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| — | — | UNIQUE (utente_id, sku) |

### Tabella `ordini`

| Colonna | Tipo | Vincoli |
|---|---|---|
| `id` | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `utente_id` | INTEGER | NOT NULL, FOREIGN KEY → `utenti(id)` ON DELETE CASCADE |
| `prodotto_id` | INTEGER | NOT NULL, FOREIGN KEY → `prodotti(id)` ON DELETE RESTRICT |
| `quantita` | INTEGER | NOT NULL CHECK (quantita > 0) |
| `prezzo_unitario` | REAL | NOT NULL CHECK (prezzo_unitario > 0) |
| `data_ordine` | TEXT | NOT NULL DEFAULT CURRENT_TIMESTAMP |
| `stato` | TEXT | NOT NULL DEFAULT 'PAGATO' CHECK (stato IN ('PAGATO', 'SPEDITO', 'CONSEGNATO', 'ANNULLATO')) |

## Regole di Isolamento Multi-Utente

Ogni query su `prodotti` e `ordini` deve filtrare per `utente_id = ?` (anti-IDOR).
Nessun utente può leggere, modificare o eliminare dati di un altro utente.