"""Tests for splitting purchases by date. All rows here are made up."""

import duckdb
import pytest

from ml.prepare.split import split


def make_data(folder, dates):
    """Write a tiny purchase table with one row per date."""
    rows = ", ".join(f"(DATE '{day}', 'abc', '0108775015')" for day in dates)
    path = (folder / "transactions_train.parquet").as_posix()
    duckdb.execute(
        f"COPY (SELECT * FROM (VALUES {rows}) AS t(t_dat, customer_id, article_id)) "
        f"TO '{path}' (FORMAT parquet)"
    )


def dates_in(path):
    rows = duckdb.execute(
        "SELECT t_dat::VARCHAR FROM read_parquet(?) ORDER BY t_dat", [str(path)]
    ).fetchall()
    return [row[0] for row in rows]


@pytest.fixture
def parts(tmp_path):
    # The last day is 22 Sept, so the dates on both sides of each border are here.
    make_data(
        tmp_path,
        ["2020-08-01", "2020-09-08", "2020-09-09", "2020-09-15", "2020-09-16", "2020-09-22"],
    )
    split(tmp_path, tmp_path / "split")
    return tmp_path / "split"


def test_test_is_the_last_seven_days(parts):
    assert dates_in(parts / "test.parquet") == ["2020-09-16", "2020-09-22"]


def test_validation_is_the_seven_days_before_that(parts):
    assert dates_in(parts / "validation.parquet") == ["2020-09-09", "2020-09-15"]


def test_train_is_everything_earlier(parts):
    assert dates_in(parts / "train.parquet") == ["2020-08-01", "2020-09-08"]


def test_every_row_lands_in_exactly_one_part(parts):
    together = [
        day for name in ("train", "validation", "test") for day in dates_in(parts / f"{name}.parquet")
    ]

    assert together == [
        "2020-08-01", "2020-09-08", "2020-09-09", "2020-09-15", "2020-09-16", "2020-09-22"
    ]


def test_too_little_history_stops_before_writing_anything(tmp_path):
    make_data(tmp_path, ["2020-09-20", "2020-09-22"])

    with pytest.raises(ValueError, match="train would be empty"):
        split(tmp_path, tmp_path / "split")

    assert not (tmp_path / "split").exists()


def test_missing_data_says_what_to_run(tmp_path):
    with pytest.raises(FileNotFoundError, match="ml.prepare.load"):
        split(tmp_path, tmp_path / "split")
