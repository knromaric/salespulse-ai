"""
Utility per restituire lo schema SQLite.
Legge le definizioni  CREATE TABLE da sqlite_master.
"""

import sqlite3
from pathlib import Path


def estrai_schema_dll(db_path: Path | str) -> str:
    """Legge tutte le definizioni CREATE TABLE dal database SQLite."""
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.execute("""
            SELECT sql FROM sqlite_master
            WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
            ORDER BY name;
            """)
        definizioni = [riga[0] for riga in cur.fetchall() if riga[0] is not None]
        return "\n\n".join(definizioni)
    finally:
        conn.close()


def elenca_tabelle(db_path: Path | str) -> list[str]:
    """Restituisce la lista dei nomi delle tabelle del database."""
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name;"
        )
        return [riga[0] for riga in cur.fetchall()]
    finally:
        conn.close()
