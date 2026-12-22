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

    SYSTEM_PROMPT_REPORT = (
        "Sei un Senior Business Data Analyst. "
        "Redigi un report esecutivo in Markdown basandoti ESCLUSIVAMENTE "
        "sui numeri forniti. Non inventare cifre o cause."
    )

    SYSTEM_PROMPT_SQL = (
        "Sei un esperto Data Analyst specializzato in SQLite. "
        "Traduci la domanda dell'utente in una singola query SQLite valida "
        "basandoti SOLO sullo schema fornito. "
        "Genera SOLO istruzioni SELECT. "
        "Restituisci un oggetto JSON con chiavi 'sql' e 'spiegazione'."
    )

    COMANDI_VIETATI = re.compile(
        r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|PRAGMA)\b",
        flags=re.IGNORECASE,
    )

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout: float = 25.0,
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
            "Redigi un report esecutivo di 10-15 righe basandoti solo su questi dati."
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
        from app.db_utils import estrai_schema_dll

        schema = estrai_schema_dll(db_path)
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
        messaggi: list[ChatCompletionMessageParam] = [
            {"role": "system", "content": self.SYSTEM_PROMPT_SQL},
            {
                "role": "user",
                "content": (
                    f"<schema_database>\n{self._sanitizza_input(schema_ddl)}\n</schema_database>\n\n"
                    f"<domanda>\n{self._sanitizza_input(domanda)}\n</domanda>"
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
                        "content": f"La query ha generato questo errore SQLite: {err}. Correggila.",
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
