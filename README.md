# 📊 SalesPulse AI

**Web app per gestire prodotti, ordini e analisi commerciali con l'AI.**

🔗 **Demo online**: https://salespulse-ai-mqu9.onrender.com/

---

## 1. Descrizione

**SalesPulse AI** è una web application Python che permette a un piccolo
negozio di gestire il proprio catalogo prodotti, registrare ordini e
ottenere analisi automatiche grazie all'Intelligenza Artificiale.

### Funzionalità principali

- **Autenticazione**: registrazione, login e logout con password sicure
  (hash `scrypt`).
- **Gestione prodotti**: crea, modifica, elimina e cerca prodotti
  (CRUD completo).
- **Gestione ordini**: registra ordini con quantità, prezzo e stato.
- **AI Text-to-SQL**: scrivi una domanda in italiano (es. *"Quali sono i
  3 prodotti più venduti?"*) e l'AI genera la query SQL, la esegue e
  mostra i risultati.
- **AI Report**: genera un report Markdown con i KPI delle vendite
  (fatturato, ordini, categorie).
- **Sicurezza**: ogni utente vede solo i propri dati (anti-IDOR),
  password hashate, query SQL parametrizzate.
- **Test automatici**: 47 test con `pytest` (copertura ~80%).

---

## 2. Architettura

Il progetto segue una **architettura a strati** (Layered Architecture)
per separare le responsabilità.

```
salespulse-ai/
├── app/
│   ├── __init__.py          # Application Factory: create_app()
│   ├── models.py            # Entità di dominio (Utente, Prodotto, Ordine)
│   ├── repository.py        # Accesso a SQLite (CRUD + anti-IDOR)
│   ├── ai_service.py        # Integrazione LLM (Ollama / Gemini)
│   ├── auth_utils.py        # Decoratore @login_required
│   ├── db_utils.py          # Introspezione schema (sqlite_master)
│   ├── exceptions.py        # Eccezioni di dominio
│   └── routes/
│       ├── __init__.py
│       ├── auth.py          # Blueprint /auth (login, registrazione, logout)
│       ├── main.py          # Blueprint / (dashboard, prodotti, ordini)
│       └── ai.py            # Blueprint /ai (text-to-SQL, report)
├── templates/               # Viste Jinja2 + Bootstrap 5
├── static/                  # CSS, JS
├── tests/                   # Test pytest
├── data/                    # Database SQLite (non versionato)
├── requirements.txt         # Dipendenze Python
├── Procfile                 # Comando di avvio per Render
└── runtime.txt              # Versione Python
```



### I tre componenti principali

| Componente | File | Responsabilità |
|---|---|---|
| **Blueprints** | `app/routes/*.py` | Gestiscono le rotte HTTP (auth, main, ai). |
| **Repository SQLite** | `app/repository.py` | Accedono al database con query parametrizzate e filtrano per `utente_id` (anti-IDOR). |
| **AIService** | `app/ai_service.py` | Incapsula le chiamate al LLM (Text-to-SQL, report). |

### Flusso di una richiesta
```
Browser → Flask (Blueprint) → Repository SQLite → Database
↓
AIService → LLM (Ollama / Gemini)

```
---

## 3. Installazione e avvio

### Prerequisiti

- Python 3.11 o superiore
- `pip`
- (Opzionale) Ollama per il modello locale, oppure una chiave API Gemini

### Installazione locale

```bash
# 1. Clona il repository
git clone https://github.com/knromaric/salespulse-ai.git
cd salespulse-ai

# 2. Crea l'ambiente virtuale
python3 -m venv .venv
source .venv/bin/activate    # Linux/macOS
# .venv\Scripts\activate     # Windows

# 3. Installa le dipendenze
pip install -r requirements.txt

# 4. Configura le variabili d'ambiente
cp .env.example .env

# Modifica .env con i tuoi valori (vedi sotto)
FLASK_SECRET_KEY=una-chiave-lunga-e-casuale
DB_PATH=data/salespulse.db
AI_API_KEY=ollama
AI_BASE_URL=http://localhost:11434/v1
AI_MODEL=qwen3:4b

# avvio in sviluppo (development)
python run.py

# avvio in produzione (Gunicorn)
gunicorn "app:create_app()" --bind 0.0.0.0:8000

# Lancio dei test
pytest -v 

# Per la copertura
pytest --cov=app --cov-report=term-missing

```

### Configurazione .env

FLASK_SECRET_KEY=una-chiave-lunga-e-casuale   

DB_PATH=data/salespulse.db    

AI_API_KEY=ollama ( o gemini api key)    

AI_BASE_URL=http://localhost:11434/v1 ( o gemini base url )   

AI_MODEL=qwen3:4b (o gemini model: gemini-3.5-flash-lite)  


## 4. Stack tecnologico
* Python 3.12

* Flask 3.1 — framework web

* SQLite — database relazionale (built-in)

* OpenAI SDK — client LLM (compatibile Ollama e Gemini)

* Jinja2 + Bootstrap 5 — template e UI

* pytest — test automatici

* ruff + black — qualità del codice

* Gunicorn — server WSGI per produzione

* Render — hosting


## 5. Struttura dei test
```
tests/
├── conftest.py              # Fixture condivise (app, client, repo)
├── test_models.py           # Test dei modelli di dominio
├── test_repository.py       # Test CRUD + anti-IDOR
├── test_ai_service.py       # Test AIService (mock LLM)
├── test_routes.py           # Test route auth e anti-IDOR
├── test_routes_main.py      # Test route main (prodotti, ordini)
└── test_db_utils.py         # Test introspezione schema
```

**47 tests**  in totale. Copertura **~80%**

## 6. Siccurezza    

* Password hashate con werkzeug.security (scrypt + salt).

* Query parametrizzate (no SQL injection).

* Anti-IDOR: ogni query filtra per utente_id.

* Anti-prompt-injection: input sanitizzati e delimitati con tag XML.

* ?mode=ro: le query Text-to-SQL girano in sola lettura.

* @login_required: tutte le rotte private protette.

* SESSION_COOKIE_HTTPONLY e SAMESITE=Lax.

## 7. Autore

**Romaric Nzekeng** — Business Analyst / aspiring Analytics Engineer

GitHub: **@knromaric**

Demo: **https://salespulse-ai-mqu9.onrender.com/**