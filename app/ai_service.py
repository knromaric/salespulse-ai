"""
Servizio AI per SalesPulse AI.
Incapsula tutti gli appelli al LLM (Ollama locale o Gemini cloud).
"""

import json
import re
import sqlite3
from pathlib import Path

from openai import APIConnectionError, APIError, APITimeoutError, OpenAI
from openai.types.chat import ChatCompletionMessageParam

from app.exceptions import ServizioAINonDisponibileError


class AIService:
    """Servizio di integrazione con il LLM."""

    SYSTEM_PROMPT_REPORT = """
    Sei un Senior Business Data Analyst. Redigi un report esecutivo in italiano
    basandoti ESCLUSIVAMENTE sui numeri della tabella.

    ## Regole OBBLIGATORIE:
    1. Usa SOLO i numeri della tabella. NON inventare cifre o cause.
    2. Formatta i numeri con due decimali e € (es. 458.00 €).
    3. Lunghezza: 10-15 righe.
    4. Struttura ESATTA in 4 sezioni:
    ## Sintesi Esecutiva
    ## Performance per Categoria
    ## Criticità
    ## Raccomandazioni
    5. Raccomandazioni = azioni concrete.
    6. NON aggiungere testo prima o dopo.

    ## Esempio di output corretto:
    ## Sintesi Esecutiva
    Fatturato totale: 857.50 € su 5 ordini. Categoria principale: Hardware.

    ## Performance per Categoria
    - Hardware: 458.00 € (2 ordini)
    - Storage: 259.98 € (1 ordine)
    - Accessori: 119.50 € (1 ordine)

    ## Criticità
    - Accessori: volume basso (1 ordine).

    ## Raccomandazioni
    - Promuovere la categoria Accessori.
    """

    SYSTEM_PROMPT_SQL = """
        Sei un esperto Data Analyst specializzato in SQLite.
        Traduci la domanda dell'utente in una singola query SQLite valida
        basandoti ESCLUSIVAMENTE sullo schema fornito e usa ESCLUSIVAMENTE le colonne presente nello schema fornito .

        ## Regole obbligatorie (da rispettare sempre):
        1. Genera SOLO istruzioni SELECT (o CTE WITH ... SELECT).
        2. Usa SOLO colonne e tabelle presenti nello schema fornito.
        3. NON inventare colonne o tabelle che non esistono nello schema.
        4. Se una colonna non esiste, NON usarla. Cerca la colonna corretta nello schema.
        5. Per aggregazioni (SUM, COUNT, AVG), usa GROUP BY.
        6. Per unire tabelle, usa JOIN sulla chiave esterna (es. ordini.prodotto_id = prodotti.id).
        7. Filtra SEMPRE per utente_id quando la tabella lo contiene (es. WHERE p.utente_id = ?).
        8. Restituisci un oggetto JSON con chiavi: "sql" e "spiegazione".

        ## Esempio:
        Schema:
        CREATE TABLE prodotti (id, utente_id, nome, prezzo, giacenza);
        CREATE TABLE ordini (id, utente_id, prodotto_id, quantita, stato);

        Domanda: "Quali sono i prodotti più venduti?"
        Risposta corretta:
        {
        "sql": "SELECT p.nome, SUM(o.quantita) AS totale_venduto FROM prodotti p JOIN ordini o ON p.id = o.prodotto_id WHERE p.utente_id = ? GROUP BY p.id, p.nome ORDER BY totale_venduto DESC",
        "spiegazione": "Unisce prodotti e ordini, raggruppa per prodotto, ordina per quantità venduta."
        }
    """

    COMANDI_VIETATI = re.compile(
        r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|PRAGMA)\b",
        flags=re.IGNORECASE,
    )

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout: float = 30.0,
    ):
        self.model = model
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
        )

    def _sanitizza_input(self, testo: str) -> str:
        """Rimuove tag XML di chiusura e compatta spazi."""
        pulito = re.sub(
            r"</?testo_utente>|</?dati_utente>|</?schema_database>",
            "",
            testo.strip(),
            flags=re.IGNORECASE,
        )
        return re.sub(r"\s+", " ", pulito)

    def _serializza_tabella_markdown(self, righe: list[dict]) -> str:
        """Converte una lista di dizionari in tabella Markdown."""
        if not righe:
            return "_Nessun dato disponibile._"

        intestazioni = list(righe[0].keys())
        header = "| " + " | ".join(str(c) for c in intestazioni) + " |"
        separatore = "| " + " | ".join("---" for _ in intestazioni) + " |"

        corpo = []
        for riga in righe:
            valori = [str(riga[c]).replace("\n", " ").replace("|", "/") for c in intestazioni]
            corpo.append("| " + " | ".join(valori) + " |")

        return "\n".join([header, separatore, *corpo])

    def genera_report_vendite(self, kpi: list[dict]) -> str:
        """
        Genera un report Markdown a partire dai KPI vendite.
        I KPI devono essere già aggregati da SQLite (SUM, GROUP BY).
        """
        if not kpi:
            raise ServizioAINonDisponibileError("Nessun KPI fornito per generare il report.")

        tabella_md = self._serializza_tabella_markdown(kpi)
        user_prompt = (
            "# Report Vendite\n\n"
            f"## KPI Vendite per Categoria\n\n{tabella_md}\n\n"
            "Redigi il report seguendo le regole del system prompt."
        )

        try:
            risposta = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT_REPORT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
                max_tokens=800,
            )
            return (risposta.choices[0].message.content or "").strip()
        except (APITimeoutError, APIConnectionError, APIError) as err:
            raise ServizioAINonDisponibileError(f"Errore comunicazione modello AI: {err}") from err

    def genera_query_sql(self, domanda: str, schema_ddl: str) -> dict[str, str]:
        """
        Traduce una domanda in linguagio naturale in una query SQLite.
        Restituisc {'sql': ..., 'spiegazione': ...}.
        """
        domanda_sicura = self._sanitizza_input(domanda)
        schema_sicuro = self._sanitizza_input(schema_ddl)

        user_prompt = (
            f"<schema_database>\n{schema_sicuro}\n</schema_database>\n\n"
            f"<domanda>\n{domanda_sicura}\n</domanda>"
        )

        try:
            risposta = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT_SQL},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.0,
                response_format={"type": "json_object"},
                max_tokens=500,
            )
            contenuto = risposta.choices[0].message.content or "{}"
            dati = json.loads(contenuto)
            return {
                "sql": dati.get("sql", ""),
                "spiegazione": dati.get("spiegazione", ""),
            }
        except json.JSONDecodeError as err:
            raise ServizioAINonDisponibileError(f"Output non è JSON valido: {err}") from err
        except (APITimeoutError, APIConnectionError, APIError) as err:
            raise ServizioAINonDisponibileError(f"Errore comunicazione modello AI: {err}") from err

    def genera_query_da_db(self, domanda: str, db_path: Path) -> dict[str, str]:
        """estrae schema et genera query SQL"""
        from app.db_utils import estrai_schema_ddl

        schema = estrai_schema_ddl(db_path)
        return self.genera_query_sql(domanda, schema)

    def valida_query_sola_lettura(self, sql: str) -> str:
        """Verifica che la query sia SELECT/WITH e non contenga comandi vietati."""
        pulita = sql.strip().rstrip(";").strip()

        if not re.match(r"\b(SELECT|WITH)\b", pulita, flags=re.IGNORECASE):
            raise ServizioAINonDisponibileError(
                "Sicurezza: sono consentite solo query SELECT o WITH."
            )
        if ";" in pulita:
            raise ServizioAINonDisponibileError(
                "Sicurezza: non sono consentite istruzioni multiple."
            )
        if self.COMANDI_VIETATI.search(pulita):
            raise ServizioAINonDisponibileError(
                "Sicurezza: rilevata parola chiave non autorizzata."
            )
        return pulita

    def esegui_select_sicura(self, db_path: Path, sql: str) -> list[dict]:
        """Esegue la query in modalità read-only (URI ?mode=ro)."""
        sql_validata = self.valida_query_sola_lettura(sql)
        uri_ro = f"{Path(db_path).resolve().as_uri()}?mode=ro"
        conn = sqlite3.connect(uri_ro, uri=True)
        conn.row_factory = sqlite3.Row
        try:
            cur = conn.execute(sql_validata)
            return [dict(row) for row in cur.fetchall()]
        finally:
            conn.close()

    def interroga_database(
        self,
        db_path: Path,
        schema_ddl: str,
        domanda: str,
        max_tentativi: int = 3,
    ) -> dict:
        """
        Traduce una domanda, valida la SQL, la esegue in read-only.
        In caso di errore SQLite, chiede al modello di correggere (self-healing).
        """
        schema_sicuro = self._sanitizza_input(schema_ddl)
        domanda_sicura = self._sanitizza_input(domanda)
        messaggi: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": self.SYSTEM_PROMPT_SQL},
            {
                "role": "user",
                "content": (
                    f"<schema_database>\n{schema_sicuro}\n</schema_database>\n\n"
                    f"<domanda>\n{domanda_sicura}\n</domanda>"
                ),
            },
        ]

        for tentativo in range(max_tentativi):
            try:
                risposta = self.client.chat.completions.create(
                    model=self.model,
                    messages=messaggi,
                    temperature=0.0,
                    response_format={"type": "json_object"},
                    max_tokens=500,
                )
                contenuto = risposta.choices[0].message.content or "{}"
                dati = json.loads(contenuto)
                sql = dati.get("sql", "")
                spiegazione = dati.get("spiegazione", "")
                risultati = self.esegui_select_sicura(db_path, sql)
                return {
                    "sql": sql,
                    "spiegazione": spiegazione,
                    "risultati": risultati,
                    "tentativi": tentativo + 1,
                }
            except sqlite3.OperationalError as err:
                messaggi.append({"role": "assistant", "content": contenuto})
                messaggi.append(
                    {
                        "role": "user",
                        "content": (
                            f"La query ha generato questo errore SQLite: {err}\n\n"
                            f"ECCOTI LO SCHEMA CORRETTO (rileggilo con attenzione):\n"
                            f"<schema_database>\n{schema_sicuro}\n</schema_database>\n\n"
                            f"Controlla lo schema e usa SOLO colonne e tabelle esistenti. "
                            f"Se una colonna non esiste, cerca quella corretta nello schema. "
                            f"Filtra SEMPRE per utente_id quando la tabella lo contiene."
                        ),
                    }
                )
            except json.JSONDecodeError as err:
                raise ServizioAINonDisponibileError(f"Output non è JSON valido: {err}") from err
            except (APITimeoutError, APIConnectionError, APIError) as err:
                raise ServizioAINonDisponibileError(
                    f"Errore comunicazione modello AI: {err}"
                ) from err

        raise ServizioAINonDisponibileError(
            "Impossibile generare una query SQLite valida dopo i tentativi previsti."
        )
