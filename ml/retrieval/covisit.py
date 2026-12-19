"""Bought together: recommend products that the same customers buy.

This is collaborative filtering. It never looks at what a product is, only at who bought it.
"""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from datetime import timedelta
from pathlib import Path

import duckdb

from ml.prepare.load import OUT_DIR, quote


def related_products(
    files: Sequence[Path],
    days: int = 28,
    per_item: int = 20,
    max_per_customer: int = 30,
) -> dict[str, list[str]]:
    """For each product: the products bought by the same customers, best first.

    Only the last `days` days of these purchase files count. A pair is scored by how many
    different customers bought both. A customer with more than `max_per_customer` products
    is cut to the newest ones, because pairs grow with the square of that number.
    """
    for file in files:
        if not file.is_file():
            raise FileNotFoundError(f"{file} not found. Run first: python -m ml.prepare.split")
    purchases = f"read_parquet([{', '.join(quote(file) for file in files)}])"

    with duckdb.connect() as con:
        con.execute(f"SET temp_directory = {quote(OUT_DIR / 'tmp')}")  # keep spill files on D:
        last = con.execute(f"SELECT max(t_dat) FROM {purchases}").fetchone()[0]
        first = last - timedelta(days=days - 1)
        rows = con.execute(
            f"""
            WITH newest AS (        -- one row per customer and product
                SELECT customer_id, article_id, max(t_dat) AS last_day
                FROM {purchases}
                WHERE t_dat >= ?
                GROUP BY customer_id, article_id
            ),
            kept AS (               -- each customer's newest products only
                SELECT customer_id, article_id
                FROM (
                    SELECT *, row_number() OVER (
                        PARTITION BY customer_id ORDER BY last_day DESC, article_id
                    ) AS place
                    FROM newest
                )
                WHERE place <= ?
            ),
            pairs AS (              -- how many customers bought both products
                SELECT a.article_id AS item, b.article_id AS other, count(*) AS customers
                FROM kept a
                JOIN kept b ON a.customer_id = b.customer_id AND a.article_id <> b.article_id
                GROUP BY item, other
            ),
            ranked AS (
                SELECT item, other, row_number() OVER (
                    PARTITION BY item ORDER BY customers DESC, other
                ) AS place
                FROM pairs
            )
            SELECT item, other FROM ranked WHERE place <= ? ORDER BY item, place
            """,
            [first, max_per_customer, per_item],
        ).fetchall()

    related: dict[str, list[str]] = defaultdict(list)
    for item, other in rows:
        related[item].append(other)
    return dict(related)


def recent_history(files: Sequence[Path], week: Path, n: int = 5) -> dict[str, list[str]]:
    """customer -> their last n different products (newest first), up to the end of these files.

    Only customers who buy something in `week` are included. A customer with no earlier
    purchases is simply missing from the answer.
    """
    for file in [*files, week]:
        if not file.is_file():
            raise FileNotFoundError(f"{file} not found. Run first: python -m ml.prepare.split")
    purchases = f"read_parquet([{', '.join(quote(file) for file in files)}])"

    with duckdb.connect() as con:
        con.execute(f"SET temp_directory = {quote(OUT_DIR / 'tmp')}")  # keep spill files on D:
        rows = con.execute(
            f"""
            SELECT customer_id,
                   list(article_id ORDER BY last_day DESC, article_id)[1:{int(n)}]
            FROM (
                SELECT customer_id, article_id, max(t_dat) AS last_day
                FROM {purchases}
                WHERE customer_id IN (SELECT customer_id FROM read_parquet({quote(week)}))
                GROUP BY customer_id, article_id
            )
            GROUP BY customer_id
            """
        ).fetchall()
    return {customer: list(products) for customer, products in rows}


def recommend(
    history: Sequence[str],
    related: Mapping[str, Sequence[str]],
    fallback: Sequence[str],
    n: int = 12,
) -> list[str]:
    """n products for one customer, from what they bought lately.

    Each product in the history votes for its related products: the higher a product
    sits in the related list, the bigger the vote. Best sellers fill any gaps.
    """
    scores: dict[str, float] = defaultdict(float)
    for item in history:
        for place, other in enumerate(related.get(item, [])):
            scores[other] += 1 / (1 + place)
    best_first = sorted(scores, key=lambda product: (-scores[product], product))
    return list(dict.fromkeys([*best_first, *fallback]))[:n]
