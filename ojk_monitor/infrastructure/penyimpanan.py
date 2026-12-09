"""Penulisan CSV dan SQLite. Satu-satunya modul yang menyentuh file keluaran."""
import sqlite3
from pathlib import Path

import pandas as pd


def tulis_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


def muat_tabel_sqlite(df: pd.DataFrame, db_path: Path, nama_tabel: str) -> None:
    """Bangun ulang database dari nol (idempotent)."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    try:
        df.to_sql(nama_tabel, con, index=False)
    finally:
        con.close()


def jalankan_query(db_path: Path, sql: str) -> pd.DataFrame:
    con = sqlite3.connect(db_path)
    try:
        return pd.read_sql_query(sql, con)
    finally:
        con.close()
