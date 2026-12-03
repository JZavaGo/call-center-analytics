import sqlite3
from pathlib import Path

import pandas as pd

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
QUERIES = ["summary", "daily", "queues", "agents", "hourly"]


def connect(path=":memory:"):
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_schema(conn):
    conn.executescript((SQL_DIR / "schema.sql").read_text())


def load(conn, agents, calls):
    calls = calls.copy()
    calls["call_start"] = calls["call_start"].dt.strftime("%Y-%m-%d %H:%M:%S")
    with conn:
        agents.to_sql("agents", conn, if_exists="append", index=False)
        calls.to_sql("calls", conn, if_exists="append", index=False)


def run_query(conn, name, threshold=20):
    sql = (SQL_DIR / f"{name}.sql").read_text()
    return pd.read_sql_query(sql, conn, params={"threshold": threshold})


def build_kpis(conn, threshold=20):
    return {name: run_query(conn, name, threshold) for name in QUERIES}
