"""Tests for scoring the best-sellers baseline. All rows here are made up."""

import duckdb
import pytest

from ml.evaluate.baseline import evaluate


def make_file(path, purchases):
    """Write a tiny purchase table. purchases is a list of (date, customer, product)."""
    rows = ", ".join(f"(DATE '{day}', '{who}', '{what}')" for day, who, what in purchases)
    duckdb.execute(
        f"COPY (SELECT * FROM (VALUES {rows}) AS t(t_dat, customer_id, article_id)) "
        f"TO '{path.as_posix()}' (FORMAT parquet)"
    )


@pytest.fixture
def results(tmp_path):
    # Each week has a different best seller, so using the wrong week changes the score.
    make_file(tmp_path / "train.parquet", [("2020-09-08", "old", "hat")])
    make_file(
        tmp_path / "validation.parquet",
        [("2020-09-15", "ana", "hat"), ("2020-09-15", "ben", "shirt"), ("2020-09-15", "cy", "shirt")],
    )
    make_file(
        tmp_path / "test.parquet",
        [("2020-09-22", "dev", "shirt"), ("2020-09-22", "eli", "sock")],
    )
    return evaluate(tmp_path)


def test_validation_is_predicted_from_train_only(results):
    assert results["validation"]["recommended"] == ["hat"]


def test_test_is_predicted_from_the_week_just_before_it(results):
    assert results["test"]["recommended"] == ["shirt", "hat"]


def test_validation_score_is_the_average_over_its_buyers(results):
    # Only ana bought a hat, so one buyer scores 1 and two score 0.
    assert results["validation"]["customers"] == 3
    assert results["validation"]["map"] == pytest.approx(1 / 3)


def test_test_score_is_the_average_over_its_buyers(results):
    # dev's shirt is in first place (1). eli's sock is not in the list (0).
    assert results["test"]["customers"] == 2
    assert results["test"]["map"] == pytest.approx(1 / 2)
