"""
OneBuk / IAECLS — Canonical Database Merger
=============================================
Safely copies all unique tables and schema objects from OneBuk/backend/onebuk.db
into the canonical DATABASE/onebuk.db, unifying the cognitive twin with
the feature apps and preventing split-brain state.
"""

import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
CANONICAL_DB = ROOT_DIR / "DATABASE" / "onebuk.db"
FEATURE_DB = ROOT_DIR / "OneBuk" / "backend" / "onebuk.db"

def merge_databases():
    print(f"Connecting to canonical DB: {CANONICAL_DB}")
    print(f"Reading from feature DB:   {FEATURE_DB}")

    if not CANONICAL_DB.exists():
        raise FileNotFoundError(f"Canonical DB not found at {CANONICAL_DB}")
    if not FEATURE_DB.exists():
        print(f"Feature DB does not exist at {FEATURE_DB}; nothing to merge.")
        return

    conn_src = sqlite3.connect(FEATURE_DB)
    conn_src.row_factory = sqlite3.Row
    cur_src = conn_src.cursor()

    conn_dst = sqlite3.connect(CANONICAL_DB)
    conn_dst.execute("PRAGMA foreign_keys = OFF;")
    conn_dst.execute("PRAGMA journal_mode = WAL;")
    cur_dst = conn_dst.cursor()

    # Get destination tables
    cur_dst.execute("SELECT name FROM sqlite_master WHERE type='table';")
    dst_tables = {row[0] for row in cur_dst.fetchall()}

    # Get source tables and schemas
    cur_src.execute("SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';")
    src_tables = cur_src.fetchall()

    merged_count = 0
    for row in src_tables:
        tname = row["name"]
        create_sql = row["sql"]
        if not create_sql:
            continue

        if tname not in dst_tables:
            print(f"Creating table '{tname}' in canonical database...")
            cur_dst.execute(create_sql)
            # Copy data
            cur_src.execute(f"SELECT * FROM \"{tname}\";")
            data_rows = cur_src.fetchall()
            if data_rows:
                cols = [d[0] for d in cur_src.description]
                placeholders = ", ".join(["?"] * len(cols))
                col_names = ", ".join([f'"{c}"' for c in cols])
                insert_sql = f'INSERT INTO "{tname}" ({col_names}) VALUES ({placeholders})'
                for drow in data_rows:
                    cur_dst.execute(insert_sql, tuple(drow))
                print(f"  -> Migrated {len(data_rows)} rows into '{tname}'.")
            merged_count += 1
        else:
            # Table exists in both. For students or shared tables, copy missing records if needed
            print(f"Table '{tname}' already exists in canonical DB; checking rows...")
            try:
                cur_src.execute(f"SELECT * FROM \"{tname}\";")
                data_rows = cur_src.fetchall()
                cols = [d[0] for d in cur_src.description]
                if cols and data_rows:
                    pk_col = cols[0]
                    cur_dst.execute(f"SELECT \"{pk_col}\" FROM \"{tname}\";")
                    existing_pks = {r[0] for r in cur_dst.fetchall()}
                    new_rows = [r for r in data_rows if r[0] not in existing_pks]
                    if new_rows:
                        placeholders = ", ".join(["?"] * len(cols))
                        col_names = ", ".join([f'"{c}"' for c in cols])
                        insert_sql = f'INSERT INTO "{tname}" ({col_names}) VALUES ({placeholders})'
                        for nrow in new_rows:
                            cur_dst.execute(insert_sql, tuple(nrow))
                        print(f"  -> Merged {len(new_rows)} new rows into '{tname}'.")
            except Exception as e:
                print(f"  -> Skipped merging rows for '{tname}': {e}")

    conn_dst.commit()
    conn_dst.execute("PRAGMA foreign_keys = ON;")
    conn_dst.close()
    conn_src.close()

    print(f"\nSuccessfully completed merge. Migrated {merged_count} unique tables to canonical DB.")

if __name__ == "__main__":
    merge_databases()
