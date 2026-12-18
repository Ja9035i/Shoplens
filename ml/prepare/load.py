"""Turn the three H&M CSV files into Parquet files.

Run from the project folder:  python -m ml.prepare.load
"""

import time
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
OUT_DIR = ROOT / "data" / "processed"

# Columns whose type we state ourselves instead of letting DuckDB guess.
# IDs are labels, not numbers: "0108775015" must keep its leading zero.
COLUMN_TYPES = {
    "articles": {"article_id": "VARCHAR", "product_code": "VARCHAR"},
    "customers": {"customer_id": "VARCHAR"},
    "transactions_train": {
        "t_dat": "DATE",
        "customer_id": "VARCHAR",
        "article_id": "VARCHAR",
        "price": "DOUBLE",
    },
}


def quote(value: object) -> str:
    """Make a value safe to put inside SQL as text."""
    return "'" + str(value).replace("'", "''") + "'"


def convert(con: duckdb.DuckDBPyConnection, csv: Path, out: Path, types: dict) -> tuple[int, int]:
    """Convert one CSV. Returns (rows in the CSV, rows in the Parquet file)."""
    column_types = ", ".join(f"{quote(name)}: {quote(kind)}" for name, kind in types.items())
    source = f"read_csv({quote(csv)}, header = true, types = {{{column_types}}})"

    # Write to a temporary name first, so a failed run never leaves half a file.
    partial = out.with_name(out.name + ".partial")
    con.execute(f"COPY (SELECT * FROM {source}) TO {quote(partial)} (FORMAT parquet, COMPRESSION zstd)")
    partial.replace(out)

    csv_rows = con.execute(f"SELECT count(*) FROM {source}").fetchone()[0]
    parquet_rows = con.execute(f"SELECT count(*) FROM read_parquet({quote(out)})").fetchone()[0]
    return csv_rows, parquet_rows


def convert_all(raw_dir: Path = RAW_DIR, out_dir: Path = OUT_DIR) -> dict[str, tuple[int, int]]:
    """Convert every file and check that no rows were lost or added."""
    missing = [f"{name}.csv" for name in COLUMN_TYPES if not (raw_dir / f"{name}.csv").is_file()]
    if missing:
        raise FileNotFoundError(f"Missing in {raw_dir}: {', '.join(missing)}")

    out_dir.mkdir(parents=True, exist_ok=True)
    counts = {}
    with duckdb.connect() as con:
        # If DuckDB runs short of memory it spills to disk. Keep that next to the data.
        con.execute(f"SET temp_directory = {quote(out_dir / 'tmp')}")
        for name, types in COLUMN_TYPES.items():
            started = time.perf_counter()
            csv = raw_dir / f"{name}.csv"
            out = out_dir / f"{name}.parquet"
            csv_rows, parquet_rows = convert(con, csv, out, types)
            if csv_rows != parquet_rows:
                raise RuntimeError(f"{name}: CSV has {csv_rows} rows, Parquet has {parquet_rows}")
            counts[name] = (csv_rows, parquet_rows)
            print(
                f"{name:<20} {parquet_rows:>12,} rows  "
                f"{csv.stat().st_size / 1e6:>8,.1f} MB -> {out.stat().st_size / 1e6:>6,.1f} MB  "
                f"{time.perf_counter() - started:>5.1f} s"
            )
    return counts


if __name__ == "__main__":
    convert_all()
