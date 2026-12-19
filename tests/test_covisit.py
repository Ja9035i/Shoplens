"""Tests for the bought-together model. All rows here are made up."""

import duckdb
import pytest

from ml.evaluate.covisit import evaluate
from ml.retrieval.covisit import recent_history, recommend, related_products


def make_file(path, purchases):
    """Write a tiny purchase table. purchases is a list of (date, customer, product)."""
    rows = ", ".join(f"(DATE '{day}', '{who}', '{product}')" for day, who, product in purchases)
    duckdb.execute(
        f"COPY (SELECT * FROM (VALUES {rows}) AS t(t_dat, customer_id, article_id)) "
        f"TO '{path.as_posix()}' (FORMAT parquet)"
    )
    return path


DAY = "2020-09-15"


# ---- related_products: which products are bought by the same customers ----


def test_products_bought_by_the_same_customer_are_related(tmp_path):
    file = make_file(
        tmp_path / "a.parquet",
        [(DAY, "c1", "shirt"), (DAY, "c1", "hat"), (DAY, "c2", "shirt"), (DAY, "c2", "hat")],
    )

    related = related_products([file])

    assert related["shirt"] == ["hat"]
    assert related["hat"] == ["shirt"]


def test_the_pair_bought_by_more_customers_comes_first(tmp_path):
    file = make_file(
        tmp_path / "a.parquet",
        [(DAY, "c1", "shirt"), (DAY, "c1", "hat")]
        + [(DAY, "c2", "shirt"), (DAY, "c2", "hat")]
        + [(DAY, "c3", "shirt"), (DAY, "c3", "sock")],
    )

    assert related_products([file])["shirt"] == ["hat", "sock"]


def test_a_tie_is_always_broken_the_same_way(tmp_path):
    file = make_file(
        tmp_path / "a.parquet",
        [(DAY, "c1", "shirt"), (DAY, "c1", "zip"), (DAY, "c1", "belt")],
    )

    assert related_products([file])["shirt"] == ["belt", "zip"]


def test_a_product_is_never_related_to_itself(tmp_path):
    file = make_file(tmp_path / "a.parquet", [(DAY, "c1", "shirt"), (DAY, "c1", "hat")])

    for item, others in related_products([file]).items():
        assert item not in others


def test_buying_the_same_product_twice_counts_one_customer_once(tmp_path):
    file = make_file(
        tmp_path / "a.parquet",
        [(DAY, "c1", "shirt"), (DAY, "c1", "hat"), (DAY, "c1", "hat"), (DAY, "c1", "hat")]
        + [(DAY, "c2", "shirt"), (DAY, "c2", "sock")]
        + [(DAY, "c3", "shirt"), (DAY, "c3", "sock")],
    )

    # sock was bought with shirt by 2 customers, hat by only 1 (even though it was bought 3 times).
    assert related_products([file])["shirt"] == ["sock", "hat"]


def test_only_the_best_few_related_products_are_kept(tmp_path):
    file = make_file(
        tmp_path / "a.parquet",
        [(DAY, "c1", "shirt"), (DAY, "c1", "a"), (DAY, "c1", "b"), (DAY, "c1", "c")],
    )

    assert related_products([file], per_item=2)["shirt"] == ["a", "b"]


def test_purchases_older_than_the_window_do_not_count(tmp_path):
    # The last day is 15 Sept, so 7 days means 9 to 15 Sept. 8 Sept is one day too old.
    file = make_file(
        tmp_path / "a.parquet",
        [("2020-09-08", "c1", "shirt"), ("2020-09-08", "c1", "coat")]
        + [(DAY, "c2", "shirt"), (DAY, "c2", "hat")],
    )

    related = related_products([file], days=7)

    assert related["shirt"] == ["hat"]
    assert "coat" not in related


def test_a_customer_with_many_products_is_cut_to_the_newest(tmp_path):
    file = make_file(
        tmp_path / "a.parquet",
        [("2020-09-13", "c1", "old"), ("2020-09-14", "c1", "mid"), (DAY, "c1", "new")],
    )

    related = related_products([file], max_per_customer=2)

    assert related["new"] == ["mid"]
    assert "old" not in related


def test_several_files_are_read_as_one_history(tmp_path):
    older = make_file(tmp_path / "train.parquet", [(DAY, "c1", "shirt")])
    newer = make_file(tmp_path / "validation.parquet", [(DAY, "c1", "hat")])

    assert related_products([older, newer])["shirt"] == ["hat"]


def test_missing_file_says_what_to_run(tmp_path):
    with pytest.raises(FileNotFoundError, match="ml.prepare.split"):
        related_products([tmp_path / "train.parquet"])


# ---- recommend: turn one customer's history into a list of products ----

BEST_SELLERS = ["b1", "b2", "b3", "b4"]


def test_recommends_what_is_related_to_the_history():
    related = {"shirt": ["hat", "sock"]}

    assert recommend(["shirt"], related, BEST_SELLERS, n=2) == ["hat", "sock"]


def test_a_product_related_to_several_history_items_wins():
    # y is related to both a and b, so it beats x, which is related to a only.
    related = {"a": ["x", "y"], "b": ["y"]}

    assert recommend(["a", "b"], related, BEST_SELLERS, n=2) == ["y", "x"]


def test_best_sellers_fill_the_gaps():
    related = {"shirt": ["hat"]}

    assert recommend(["shirt"], related, BEST_SELLERS, n=3) == ["hat", "b1", "b2"]


def test_a_customer_with_no_history_gets_the_best_sellers():
    assert recommend([], {"shirt": ["hat"]}, BEST_SELLERS, n=3) == ["b1", "b2", "b3"]


def test_a_product_is_never_listed_twice():
    related = {"shirt": ["b1", "hat"]}

    assert recommend(["shirt"], related, BEST_SELLERS, n=4) == ["b1", "hat", "b2", "b3"]


def test_never_more_than_n_products():
    related = {"shirt": ["a", "b", "c", "d", "e"]}

    assert len(recommend(["shirt"], related, BEST_SELLERS, n=3)) == 3


# ---- recent_history: what each customer bought lately, newest first ----


def test_history_is_newest_first_and_cut_to_n(tmp_path):
    past = make_file(
        tmp_path / "past.parquet",
        [("2020-09-13", "c1", "old"), ("2020-09-14", "c1", "mid"), (DAY, "c1", "new")],
    )
    week = make_file(tmp_path / "week.parquet", [("2020-09-22", "c1", "coat")])

    assert recent_history([past], week, n=2) == {"c1": ["new", "mid"]}


def test_history_is_given_only_for_customers_who_buy_in_the_week(tmp_path):
    past = make_file(tmp_path / "past.parquet", [(DAY, "c1", "shirt"), (DAY, "c2", "hat")])
    week = make_file(tmp_path / "week.parquet", [("2020-09-22", "c1", "coat")])

    assert list(recent_history([past], week)) == ["c1"]


def test_history_ties_on_the_same_day_are_broken_by_product_id(tmp_path):
    past = make_file(tmp_path / "past.parquet", [(DAY, "c1", "shirt"), (DAY, "c1", "hat")])
    week = make_file(tmp_path / "week.parquet", [("2020-09-22", "c1", "coat")])

    assert recent_history([past], week) == {"c1": ["hat", "shirt"]}


# ---- evaluate: score both methods on the validation week and the test week ----


@pytest.fixture
def results(tmp_path):
    make_file(
        tmp_path / "train.parquet",
        [("2020-09-08", "ana", "shirt"), ("2020-09-08", "ana", "hat")]
        + [("2020-09-08", "ben", "shirt"), ("2020-09-08", "ben", "hat")]
        + [("2020-09-08", "cy", "shirt")],
    )
    make_file(
        tmp_path / "validation.parquet",
        [("2020-09-15", "ana", "hat"), ("2020-09-15", "ben", "hat")]
        + [("2020-09-15", "cy", "hat"), ("2020-09-15", "zed", "sock")],
    )
    make_file(tmp_path / "test.parquet", [("2020-09-22", "ana", "sock")])
    return evaluate(tmp_path)


def test_validation_counts_all_buyers_and_those_with_history(results):
    # zed is new: no history, so zed gets the best sellers.
    assert results["validation"]["customers"] == 4
    assert results["validation"]["with_history"] == 3


def test_validation_scores_of_best_sellers(results):
    # Best sellers are [shirt, hat]. A hat buyer scores 1/2. zed scores 0.
    assert results["validation"]["best_sellers"]["map"] == pytest.approx(3 * 0.5 / 4)
    assert results["validation"]["best_sellers"]["recall"] == pytest.approx(3 / 4)


def test_validation_scores_of_bought_together(results):
    # ana, ben and cy are all shown the hat first (1). zed still scores 0.
    assert results["validation"]["bought_together"]["map"] == pytest.approx(3 / 4)
    assert results["validation"]["bought_together"]["recall"] == pytest.approx(3 / 4)


def test_test_week_learns_from_train_and_validation(results):
    # Best sellers of 9 to 15 Sept are [hat, sock]: sock is in place 2 (1/2).
    # ana's history is [hat, shirt], so she gets [hat, shirt, sock]: sock is in place 3 (1/3).
    assert results["test"]["customers"] == 1
    assert results["test"]["with_history"] == 1
    assert results["test"]["best_sellers"]["map"] == pytest.approx(1 / 2)
    assert results["test"]["bought_together"]["map"] == pytest.approx(1 / 3)
