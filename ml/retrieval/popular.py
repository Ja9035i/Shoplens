"""The simplest recommender there is: whatever sold most recently."""

from collections.abc import Sequence
from datetime import timedelta
from pathlib import Path

import duckdb

from ml.prepare.load import quote


def best_sellers(files: Sequence[Path], n: int = 12, days: int = 7) -> list[str]:
    """The n products sold most in the last `days` days of these purchase files."""
    for file in files:
        if not file.is_file():
            raise FileNotFoundError(f"{file} not found. Run first: python -m ml.prepare.split")
    purchases = f"read_parquet([{', '.join(quote(file) for file in files)}])"

    with duckdb.connect() as con:
        last = con.execute(f"SELECT max(t_dat) FROM {purchases}").fetchone()[0]
        first = last - timedelta(days=days - 1)
        rows = con.execute(
            f"""
            SELECT article_id
            FROM {purchases}
            WHERE t_dat >= ?
            GROUP BY article_id
            ORDER BY count(*) DESC, article_id
            LIMIT ?
            """,
            [first, n],
        ).fetchall()
    return [row[0] for row in rows]
