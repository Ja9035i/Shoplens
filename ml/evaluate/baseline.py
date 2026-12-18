"""Score the best-sellers baseline on the validation week and the test week.

Run from the project folder:  python -m ml.evaluate.baseline
"""

from collections.abc import Sequence
from pathlib import Path

import duckdb

from ml.evaluate.metrics import map_at_k
from ml.prepare.load import ROOT, quote
from ml.prepare.split import SPLIT_DIR
from ml.retrieval.popular import best_sellers

REPORT = ROOT / "reports" / "results.md"


def bought_in(file: Path) -> dict[str, set[str]]:
    """customer -> the products that customer bought in this file."""
    with duckdb.connect() as con:
        rows = con.execute(
            f"SELECT customer_id, list(DISTINCT article_id) "
            f"FROM read_parquet({quote(file)}) GROUP BY customer_id"
        ).fetchall()
    return {customer: set(products) for customer, products in rows}


def score_week(history: Sequence[Path], week: Path) -> dict:
    # Choose the products BEFORE looking at the week we grade on.
    recommended = best_sellers(history)
    bought = bought_in(week)
    same_for_everyone = dict.fromkeys(bought, recommended)
    return {
        "recommended": recommended,
        "customers": len(bought),
        "map": map_at_k(same_for_everyone, bought, k=12),
    }


def evaluate(split_dir: Path = SPLIT_DIR) -> dict[str, dict]:
    train = split_dir / "train.parquet"
    validation = split_dir / "validation.parquet"
    test = split_dir / "test.parquet"
    return {
        "validation": score_week([train], validation),
        "test": score_week([train, validation], test),
    }


def report(results: dict[str, dict]) -> str:
    lines = [
        "# Results",
        "",
        "Measured on the H&M data. Written by `python -m ml.evaluate.baseline`.",
        "",
        "Scores are averaged over the customers who bought something in that week.",
        "",
        "| Method | Week | Customers | MAP@12 |",
        "|---|---|---:|---:|",
    ]
    for week, result in results.items():
        lines.append(
            f"| Best sellers of the previous 7 days | {week} "
            f"| {result['customers']:,} | {result['map']:.5f} |"
        )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    text = report(evaluate())
    REPORT.write_text(text, encoding="utf-8")
    print(text)
