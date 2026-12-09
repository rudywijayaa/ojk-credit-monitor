"""
Load lpbbti_latest.csv ke SQLite dan jalankan semua query di sql/analysis.sql.
Hasil tiap query disimpan sebagai CSV di reports/.

Dipanggil dari run.sh. Bisa juga dijalankan langsung:
    python3 src/load_and_report.py
"""
import os
import sqlite3
import pandas as pd

DB_PATH = "data/processed/warehouse.sqlite"
SRC_CSV = "data/processed/lpbbti_latest.csv"
SQL_PATH = "sql/analysis.sql"
REPORT_DIR = "reports"
NAMES = [
    "q0_audit", "q1_pulau", "q2_kontribusi", "q3_mom",
    "q4_yoy", "q5_ranking", "q6_top5_frekuensi", "q7_growth_vs_twp90",
]


def split_sql(text):
    """Buang baris komentar, lalu pisah per ';'."""
    clean = "\n".join(l for l in text.splitlines() if not l.strip().startswith("--"))
    return [s.strip() for s in clean.split(";") if s.strip()]


def main():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    os.makedirs(REPORT_DIR, exist_ok=True)

    df = pd.read_csv(SRC_CSV)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)  # idempotent: selalu rebuild dari CSV
    con = sqlite3.connect(DB_PATH)
    df.to_sql("fact_lpbbti", con, index=False)

    stmts = split_sql(open(SQL_PATH, encoding="utf-8").read())
    if len(stmts) != len(NAMES):
        raise SystemExit(f"Jumlah query {len(stmts)} tidak sama dengan {len(NAMES)} nama")

    for name, sql in zip(NAMES, stmts):
        out = pd.read_sql_query(sql, con)
        out.to_csv(os.path.join(REPORT_DIR, f"{name}.csv"), index=False)
        print(f"{name}: {len(out)} baris")

    con.close()
    print(f"Database: {DB_PATH}")


if __name__ == "__main__":
    main()
