"""Score "bought together" against the best-sellers baseline, on the validation and test weeks.

Run from the project folder:  python -m ml.evaluate.covisit
It writes reports/results.md, with the baseline rows too.
"""

from collections.abc import Mapping, Sequence
from pathlib import Path

from ml.evaluate.baseline import REPORT, bought_in
from ml.evaluate.metrics import map_at_k, mean_recall_at_k
from ml.prepare.split import SPLIT_DIR
from ml.retrieval.covisit import recent_history, recommend, related_products
from ml.retrieval.popular import best_sellers

K = 12


def scores(recommended: Mapping, bought: Mapping) -> dict[str, float]:
    return {
        "map": map_at_k(recommended, bought, k=K),
        "recall": mean_recall_at_k(recommended, bought, k=K),
    }


def score_week(history: Sequence[Path], week: Path) -> dict:
    # Everything is learned from the history files BEFORE looking at the week we grade on.
    best = best_sellers(history)
    related = related_products(history)
    bought = bought_in(week)
    histories = recent_history(history, week)

    same_for_everyone = dict.fromkeys(bought, best)
    from_history = {
        customer: recommend(histories.get(customer, []), related, best, n=K) for customer in bought
    }
    return {
        "customers": len(bought),
        "with_history": len(histories),
        "best_sellers": scores(same_for_everyone, bought),
        "bought_together": scores(from_history, bought),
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
        "Measured on the H&M data. Written by `python -m ml.evaluate.covisit`.",
        "",
        "Scores are averaged over the customers who bought something in that week.",
        "",
        "| Method | Week | Customers | MAP@12 | Recall@12 |",
        "|---|---|---:|---:|---:|",
    ]
    methods = [
        ("best_sellers", "Best sellers of the previous 7 days"),
        ("bought_together", "Bought together (last 28 days), best sellers fill the gaps"),
    ]
    for key, name in methods:
        for week, result in results.items():
            lines.append(
                f"| {name} | {week} | {result['customers']:,} "
                f"| {result[key]['map']:.5f} | {result[key]['recall']:.5f} |"
            )
    lines += ["", "Customers who had an earlier purchase to learn from:", ""]
    for week, result in results.items():
        share = result["with_history"] / result["customers"]
        lines.append(
            f"- {week}: {result['with_history']:,} of {result['customers']:,} ({share:.0%})"
        )
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    text = report(evaluate())
    REPORT.write_text(text, encoding="utf-8")
    print(text)
