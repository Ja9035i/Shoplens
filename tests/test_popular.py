"""Tests for finding the best-selling products. All rows here are made up."""

import duckdb
import pytest

from ml.retrieval.popular import best_sellers


def make_file(path, purchases):
    """Write a tiny purchase table. purchases is a list of (date, product)."""
    rows = ", ".join(f"(DATE '{day}', 'abc', '{product}')" for day, product in purchases)
    duckdb.execute(
        f"COPY (SELECT * FROM (VALUES {rows}) AS t(t_dat, customer_id, article_id)) "
        f"TO '{path.as_posix()}' (FORMAT parquet)"
    )
    return path


def test_the_product_sold_most_comes_first(tmp_path):
    file = make_file(
        tmp_path / "a.parquet",
        [("2020-09-15", "sock")] + [("2020-09-15", "shirt")] * 3 + [("2020-09-15", "hat")] * 2,
    )

    assert best_sellers([file]) == ["shirt", "hat", "sock"]


def test_only_n_products_are_returned(tmp_path):
    file = make_file(
        tmp_path / "a.parquet",
        [("2020-09-15", "sock")] + [("2020-09-15", "shirt")] * 3 + [("2020-09-15", "hat")] * 2,
    )

    assert best_sellers([file], n=2) == ["shirt", "hat"]


def test_sales_older_than_the_window_do_not_count(tmp_path):
    # The last day is 15 Sept, so 7 days means 9 to 15 Sept. 8 Sept is one day too old.
    file = make_file(
        tmp_path / "a.parquet",
        [("2020-09-08", "coat")] * 50 + [("2020-09-09", "hat")] * 2 + [("2020-09-15", "shirt")],
    )

    assert best_sellers([file], days=7) == ["hat", "shirt"]


def test_a_tie_is_always_broken_the_same_way(tmp_path):
    file = make_file(
        tmp_path / "a.parquet", [("2020-09-15", "c"), ("2020-09-15", "a"), ("2020-09-15", "b")]
    )

    assert best_sellers([file]) == ["a", "b", "c"]


def test_several_files_are_read_as_one_history(tmp_path):
    older = make_file(tmp_path / "train.parquet", [("2020-09-08", "coat")] * 50)
    newer = make_file(tmp_path / "validation.parquet", [("2020-09-15", "shirt")])

    assert best_sellers([older, newer], days=7) == ["shirt"]


def test_missing_file_says_what_to_run(tmp_path):
    with pytest.raises(FileNotFoundError, match="ml.prepare.split"):
        best_sellers([tmp_path / "train.parquet"])
