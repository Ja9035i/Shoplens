"""Split the purchases by date into train, validation and test.

Run from the project folder:  python -m ml.prepare.split

    train        everything before the last 14 days   the model learns from this
    validation   the 7 days after that                we choose settings with this
    test         the last 7 days                      we report the final score on this
"""

from datetime import timedelta
from pathlib import Path

import duckdb

from ml.prepare.load import OUT_DIR, quote

SPLIT_DIR = OUT_DIR / "split"
DAYS = 7  # length of the validation period and of the test period


def split(data_dir: Path = OUT_DIR, out_dir: Path = SPLIT_DIR) -> None:
    source = data_dir / "transactions_train.parquet"
    if not source.is_file():
        raise FileNotFoundError(f"{source} not found. Run first: python -m ml.prepare.load")
    purchases = f"read_parquet({quote(source)})"

    with duckdb.connect() as con:
        con.execute(f"SET temp_directory = {quote(data_dir / 'tmp')}")

        # The borders come from the last day in the data, not from today's date.
        last = con.execute(f"SELECT max(t_dat) FROM {purchases}").fetchone()[0]
        test_start = last - timedelta(days=DAYS - 1)
        validation_start = test_start - timedelta(days=DAYS)

        parts = {
            "train": f"t_dat < DATE '{validation_start}'",
            "validation": f"t_dat >= DATE '{validation_start}' AND t_dat < DATE '{test_start}'",
            "test": f"t_dat >= DATE '{test_start}'",
        }

        # Look at all three parts before writing any of them.
        summary = {}
        for name, condition in parts.items():
            summary[name] = con.execute(
                f"SELECT count(*), min(t_dat), max(t_dat) FROM {purchases} WHERE {condition}"
            ).fetchone()
            if summary[name][0] == 0:
                raise ValueError(f"{name} would be empty. Is there enough history in {source}?")

        out_dir.mkdir(parents=True, exist_ok=True)
        for name, condition in parts.items():
            out = out_dir / f"{name}.parquet"
            partial = out.with_name(out.name + ".partial")
            con.execute(
                f"COPY (SELECT * FROM {purchases} WHERE {condition}) "
                f"TO {quote(partial)} (FORMAT parquet, COMPRESSION zstd)"
            )
            partial.replace(out)
            rows, first_day, last_day = summary[name]
            print(f"{name:<11} {first_day} to {last_day}  {rows:>12,} rows")


if __name__ == "__main__":
    split()
