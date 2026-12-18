"""Talking to PostgreSQL: how to connect, and the two questions the API asks."""

import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

PRODUCT_COLUMNS = "article_id, name, product_type, product_group, colour, department, description"


def connect(dbname: str = "shoplens", autocommit: bool = False) -> psycopg.Connection:
    """Open a connection. The password comes from .env, never from the code."""
    password = os.environ.get("POSTGRES_PASSWORD")
    if not password:
        raise RuntimeError("POSTGRES_PASSWORD is not set. Copy .env.example to .env and fill it in.")
    return psycopg.connect(
        host=os.environ.get("POSTGRES_HOST", "127.0.0.1"),
        port=int(os.environ.get("POSTGRES_PORT", "5434")),
        user="shoplens",
        password=password,
        dbname=dbname,
        autocommit=autocommit,
    )


def get_product(conn: psycopg.Connection, article_id: str) -> dict | None:
    """One product as a dictionary, or None if there is no such product."""
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(f"SELECT {PRODUCT_COLUMNS} FROM products WHERE article_id = %s", (article_id,))
        return cur.fetchone()


def get_trending(conn: psycopg.Connection) -> list[dict]:
    """The trending products with their details, best seller first."""
    columns = ", ".join(f"p.{name}" for name in PRODUCT_COLUMNS.split(", "))
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"SELECT {columns} FROM trending t "
            f"JOIN products p ON p.article_id = t.article_id ORDER BY t.rank"
        )
        return cur.fetchall()
