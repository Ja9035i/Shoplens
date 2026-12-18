"""Fill PostgreSQL with the products and the trending list.

Run from the project folder (the database must be running):  python -m backend.api.load_products

This is a full reload: the old tables are dropped and built again, so running it twice is safe.
"""

from collections.abc import Sequence
from pathlib import Path

import duckdb
import psycopg

from backend.api.db import connect
from ml.prepare.load import OUT_DIR
from ml.retrieval.popular import best_sellers

ARTICLES = OUT_DIR / "articles.parquet"
PURCHASES = OUT_DIR / "transactions_train.parquet"

CREATE_TABLES = """
DROP TABLE IF EXISTS trending;
DROP TABLE IF EXISTS products;

CREATE TABLE products (
    article_id    text PRIMARY KEY,
    name          text NOT NULL,
    product_type  text NOT NULL,
    product_group text NOT NULL,
    colour        text NOT NULL,
    department    text NOT NULL,
    description   text            -- 416 products have none, so this one may be empty
);

CREATE TABLE trending (
    rank       integer PRIMARY KEY,
    article_id text NOT NULL REFERENCES products (article_id)
);
"""


def create_tables(conn: psycopg.Connection) -> None:
    """Throw away the old tables and make new, empty ones."""
    conn.execute(CREATE_TABLES)
    conn.commit()


def insert_products(conn: psycopg.Connection, articles: Path) -> int:
    """Copy the product columns we need from the Parquet file into PostgreSQL."""
    rows = duckdb.execute(
        """
        SELECT article_id, prod_name, product_type_name, product_group_name,
               colour_group_name, department_name, detail_desc
        FROM read_parquet(?)
        """,
        [str(articles)],
    ).fetchall()
    with conn.cursor() as cur:
        with cur.copy("COPY products FROM STDIN") as copy:
            for row in rows:
                copy.write_row(row)
    return len(rows)


def insert_trending(conn: psycopg.Connection, article_ids: Sequence[str]) -> int:
    """Store the trending list. The first product gets rank 1."""
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO trending (rank, article_id) VALUES (%s, %s)",
            list(enumerate(article_ids, start=1)),
        )
    return len(article_ids)


def load(conn: psycopg.Connection, articles: Path, trending_ids: Sequence[str]) -> tuple[int, int]:
    """Rebuild both tables. Returns (products loaded, trending loaded)."""
    create_tables(conn)
    products = insert_products(conn, articles)
    trending = insert_trending(conn, trending_ids)
    conn.commit()
    return products, trending


def main() -> None:
    for file in (ARTICLES, PURCHASES):
        if not file.is_file():
            raise FileNotFoundError(f"{file} not found. Run first: python -m ml.prepare.load")
    trending_ids = best_sellers([PURCHASES])  # the 12 best sellers of the last 7 days
    with connect() as conn:
        products, trending = load(conn, ARTICLES, trending_ids)
    print(f"Loaded {products:,} products and {trending} trending products.")


if __name__ == "__main__":
    main()
