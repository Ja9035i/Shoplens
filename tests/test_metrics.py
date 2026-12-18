"""Tests for Recall@K and MAP@12. Every expected value is worked out by hand."""

import pytest

from ml.evaluate.metrics import (
    average_precision_at_k,
    map_at_k,
    mean_recall_at_k,
    recall_at_k,
)


@pytest.mark.parametrize(
    "recommended, bought, k, expected",
    [
        (["A", "B", "C", "D"], {"A", "C", "E"}, 4, 2 / 3),  # found A and C, missed E
        (["A", "B", "C", "D"], {"A", "C", "E"}, 2, 1 / 3),  # only the first 2 count
        (["A", "B"], {"A", "B"}, 12, 1.0),  # found everything
        (["X", "Y"], {"A"}, 12, 0.0),  # found nothing
        ([], {"A"}, 12, 0.0),  # recommended nothing
        (["A", "A"], {"A", "B"}, 12, 1 / 2),  # the same hit twice counts once
    ],
)
def test_recall_at_k(recommended, bought, k, expected):
    assert recall_at_k(recommended, bought, k) == pytest.approx(expected)


@pytest.mark.parametrize(
    "recommended, bought, k, expected",
    [
        # Hits at places 1 and 3: (1/1 + 2/3) / 3 items bought
        (["A", "B", "C", "D"], {"A", "C", "E"}, 12, (1 + 2 / 3) / 3),
        # Same single hit, first at the top, then in third place
        (["A", "X", "Y"], {"A"}, 12, 1.0),
        (["X", "Y", "A"], {"A"}, 12, 1 / 3),
        # A hit below the cut-off does not count
        (["X", "Y", "A"], {"A"}, 2, 0.0),
        # Bought 3 but only 2 places exist, so we divide by 2
        (["A", "B"], {"A", "B", "C"}, 2, 1.0),
        # Repeating a correct item earns nothing extra
        (["A", "A"], {"A", "B"}, 12, 1 / 2),
    ],
)
def test_average_precision_at_k(recommended, bought, k, expected):
    assert average_precision_at_k(recommended, bought, k) == pytest.approx(expected)


def test_map_is_the_average_over_customers():
    recommended = {"asha": ["A", "X"], "ben": ["X", "Y", "B"]}
    bought = {"asha": {"A"}, "ben": {"B"}}

    assert map_at_k(recommended, bought) == pytest.approx((1 + 1 / 3) / 2)


def test_a_buyer_with_no_recommendations_scores_zero():
    recommended = {"asha": ["A"]}
    bought = {"asha": {"A"}, "ben": {"B"}}

    assert map_at_k(recommended, bought) == pytest.approx(1 / 2)
    assert mean_recall_at_k(recommended, bought, k=12) == pytest.approx(1 / 2)


def test_people_who_bought_nothing_are_not_scored():
    recommended = {"asha": ["A"], "window_shopper": ["B"]}
    bought = {"asha": {"A"}, "window_shopper": set()}

    assert map_at_k(recommended, bought) == 1.0


def test_no_buyers_at_all_is_an_error():
    with pytest.raises(ValueError, match="no customers"):
        map_at_k({}, {})


@pytest.mark.parametrize("score", [recall_at_k, average_precision_at_k])
def test_k_must_be_positive(score):
    with pytest.raises(ValueError, match="k must be"):
        score(["A"], {"A"}, 0)


@pytest.mark.parametrize("score", [recall_at_k, average_precision_at_k])
def test_scoring_someone_who_bought_nothing_is_an_error(score):
    with pytest.raises(ValueError, match="bought is empty"):
        score(["A"], set(), 12)
