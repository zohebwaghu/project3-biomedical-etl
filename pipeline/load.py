"""
load.py
Upserts processed CSVs into SQLite (dev) or PostgreSQL (prod).
"""

import argparse
import logging
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

PROCESSED_DIR = Path(__file__).parents[1] / "data" / "processed"
SCHEMA_FILE   = Path(__file__).parents[1] / "schema" / "schema.sql"
DEFAULT_DB    = f"sqlite:///{Path(__file__).parents[1] / 'data' / 'biomedical.db'}"

TABLE_MAP = {
    "clinical_trials":  ("clinical_trials",  "nct_id"),
    "nih_grants":        ("nih_grants",        "project_num"),
    "federal_contracts": ("federal_contracts", "award_id"),
}


def get_engine(db_url: str):
    return create_engine(db_url, echo=False)


def init_schema(engine) -> None:
    if not SCHEMA_FILE.exists():
        log.warning("Schema file not found at %s", SCHEMA_FILE)
        return
    ddl = SCHEMA_FILE.read_text()
    with engine.begin() as conn:
        for stmt in ddl.split(";"):
            stmt = stmt.strip()
            if stmt:
                conn.execute(text(stmt))
    log.info("Schema initialized from %s", SCHEMA_FILE)


def upsert(engine, table: str, df: pd.DataFrame, pk: str) -> int:
    """
    Simple upsert: delete existing rows by PK, then insert.
    Works with SQLite; for PostgreSQL use ON CONFLICT DO UPDATE.
    """
    if pk not in df.columns:
        log.warning("PK '%s' not found in %s — skipping upsert", pk, table)
        return 0

    existing_pks = df[pk].dropna().tolist()
    with engine.begin() as conn:
        if existing_pks:
            placeholders = ", ".join([f"'{v}'" for v in existing_pks])
            conn.execute(text(f"DELETE FROM {table} WHERE {pk} IN ({placeholders})"))
        df.to_sql(table, conn, if_exists="append", index=False)

    log.info("Upserted %d rows into %s", len(df), table)
    return len(df)


def run(db_url: str = DEFAULT_DB, init: bool = False):
    engine = get_engine(db_url)
    if init:
        init_schema(engine)

    for csv_name, (table, pk) in TABLE_MAP.items():
        csv_path = PROCESSED_DIR / f"{csv_name}.csv"
        if not csv_path.exists():
            log.warning("Processed file not found: %s", csv_path)
            continue
        df = pd.read_csv(csv_path)
        upsert(engine, table, df, pk)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load processed data into database")
    parser.add_argument("--db", default=DEFAULT_DB, help="SQLAlchemy DB URL")
    parser.add_argument("--init-schema", action="store_true", help="Initialize DB schema first")
    args = parser.parse_args()
    run(db_url=args.db, init=args.init_schema)
