"""Check the data before anything is built on it.

Run from the project folder:  python -m ml.prepare.checks

Writes reports/data_quality.md. Stops with an error if the data is bad.
"""

from datetime import date
from pathlib import Path

import duckdb

from ml.prepare.load import OUT_DIR, ROOT, quote

REPORT = ROOT / "reports" / "data_quality.md"

# The period the H&M competition data covers. A date outside it means a wrong or damaged file.
FIRST_DATE = date(2018, 9, 20)
LAST_DATE = date(2020, 9, 22)

TABLES = ("articles", "customers", "transactions_train")

# These columns must never be empty. Other columns may have gaps, which we only report.
REQUIRED = {
    "articles": ("article_id",),
    "customers": ("customer_id",),
    "transactions_train": ("t_dat", "customer_id", "article_id", "price", "sales_channel_id"),
}


class DataQualityError(RuntimeError):
    """The data broke a rule that later steps depend on."""


def count(con: duckdb.DuckDBPyConnection, sql: str) -> int:
    return con.execute(sql).fetchone()[0]


def open_tables(con: duckdb.DuckDBPyConnection, data_dir: Path) -> None:
    """Give each Parquet file a short table name."""
    for name in TABLES:
        path = data_dir / f"{name}.parquet"
        if not path.is_file():
            raise FileNotFoundError(f"{path} not found. Run first: python -m ml.prepare.load")
        con.execute(f"CREATE VIEW {name} AS SELECT * FROM read_parquet({quote(path)})")


def missing_values(con: duckdb.DuckDBPyConnection) -> list[tuple[str, str, int]]:
    """(table, column, empty rows) for every column that has gaps."""
    gaps = []
    for table in TABLES:
        columns = [row[0] for row in con.execute(f"DESCRIBE {table}").fetchall()]
        # count(*) counts rows; count(column) skips empty ones. The difference is the gap.
        sums = ", ".join(f'count(*) - count("{column}")' for column in columns)
        empties = con.execute(f"SELECT {sums} FROM {table}").fetchone()
        gaps += [(table, column, empty) for column, empty in zip(columns, empties) if empty]
    return gaps


def blocking_checks(con: duckdb.DuckDBPyConnection, gaps: list) -> list[tuple[str, int]]:
    """(rule, number of bad rows). Any number above zero stops the run."""
    required_empty = sum(empty for table, column, empty in gaps if column in REQUIRED[table])
    results = [("Empty required values", required_empty)]

    for table, key in (("articles", "article_id"), ("customers", "customer_id")):
        results.append(
            (f"Duplicate {key}", count(con, f"SELECT count({key}) - count(DISTINCT {key}) FROM {table}"))
        )

    # ANTI JOIN keeps the purchases that find NO match in the other table.
    for table, key in (("articles", "article_id"), ("customers", "customer_id")):
        unknown = f"SELECT count(*) FROM transactions_train ANTI JOIN {table} USING ({key})"
        results.append((f"Unknown {key} in purchases", count(con, unknown)))

    outside = (
        "SELECT count(*) FROM transactions_train "
        f"WHERE t_dat < DATE '{FIRST_DATE}' OR t_dat > DATE '{LAST_DATE}'"
    )
    results.append((f"Dates outside {FIRST_DATE} to {LAST_DATE}", count(con, outside)))
    results.append(
        ("Price of zero or less", count(con, "SELECT count(*) FROM transactions_train WHERE price <= 0"))
    )
    channel = "SELECT count(*) FROM transactions_train WHERE sales_channel_id NOT IN (1, 2)"
    results.append(("Unknown sales channel", count(con, channel)))
    return results


def repeated_purchases(con: duckdb.DuckDBPyConnection) -> int:
    """Extra rows that are identical to another one, such as buying two of the same item."""
    columns = ", ".join(REQUIRED["transactions_train"])
    return count(
        con,
        f"SELECT coalesce(sum(copies - 1), 0) FROM "
        f"(SELECT count(*) AS copies FROM transactions_train GROUP BY {columns})",
    )


def build_report(rows: dict, gaps: list, rules: list, repeated: int, dates: tuple) -> str:
    failed = any(bad for _, bad in rules) or not all(rows.values())
    first, last, days = dates
    lines = [
        "# Data quality report",
        "",
        "Written by `python -m ml.prepare.checks`. Do not edit by hand.",
        "",
        f"**Result: {'FAIL' if failed else 'PASS'}**",
        "",
        "## Rows",
        "| Table | Rows |",
        "|---|---|",
        *[f"| {table} | {number:,} |" for table, number in rows.items()],
        "",
        "## Rules that stop the run",
        "| Rule | Bad rows | Status |",
        "|---|---|---|",
        *[f"| {rule} | {bad:,} | {'FAIL' if bad else 'ok'} |" for rule, bad in rules],
        "",
        "## Allowed, but good to know",
        "| Finding | Rows | Status |",
        "|---|---|---|",
        f"| Repeated purchase rows | {repeated:,} | info |",
        "",
        "## Missing values",
        "| Table | Column | Empty rows | Share |",
        "|---|---|---|---|",
        *[
            f"| {table} | {column} | {empty:,} | {empty / rows[table]:.1%} |"
            for table, column, empty in gaps
        ],
        "",
        "## Date range",
        f"Purchases run from {first} to {last}, on {days:,} different days.",
        "",
    ]
    return "\n".join(lines)


def check(data_dir: Path = OUT_DIR, report: Path = REPORT) -> None:
    """Run every check, write the report, then raise if a rule was broken."""
    with duckdb.connect() as con:
        con.execute(f"SET temp_directory = {quote(data_dir / 'tmp')}")
        open_tables(con, data_dir)
        rows = {table: count(con, f"SELECT count(*) FROM {table}") for table in TABLES}
        gaps = missing_values(con)
        rules = blocking_checks(con, gaps)
        repeated = repeated_purchases(con)
        dates = con.execute(
            "SELECT min(t_dat), max(t_dat), count(DISTINCT t_dat) FROM transactions_train"
        ).fetchone()

    # Write first, raise second: a failed run must still explain itself.
    text = build_report(rows, gaps, rules, repeated, dates)
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(text, encoding="utf-8")

    broken = [f"{rule}: {bad:,} rows" for rule, bad in rules if bad]
    broken += [f"{table} has no rows" for table, number in rows.items() if not number]
    if broken:
        raise DataQualityError("; ".join(broken) + f". See {report}")


if __name__ == "__main__":
    check()
    print(f"All checks passed. Report: {REPORT}")
