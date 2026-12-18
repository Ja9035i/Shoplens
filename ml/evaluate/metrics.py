"""How good is a list of recommendations?

recommended: product IDs, best guess first.
bought:      the product IDs the customer really bought afterwards.
"""

from collections.abc import Collection, Hashable, Mapping, Sequence


def top_k(recommended: Sequence[Hashable], k: int) -> list[Hashable]:
    """The first k recommendations. A product listed twice is kept only once."""
    if k < 1:
        raise ValueError(f"k must be 1 or more, got {k}")
    return list(dict.fromkeys(recommended))[:k]


def wanted_products(bought: Collection[Hashable]) -> set[Hashable]:
    """The products to look for. Both scores divide by their number, so there must be some."""
    if not bought:
        raise ValueError("bought is empty, so there is nothing to score")
    return set(bought)


def recall_at_k(recommended: Sequence[Hashable], bought: Collection[Hashable], k: int) -> float:
    """Of the products the customer bought, what share is in our first k?"""
    wanted = wanted_products(bought)
    hits = wanted.intersection(top_k(recommended, k))
    return len(hits) / len(wanted)


def average_precision_at_k(
    recommended: Sequence[Hashable], bought: Collection[Hashable], k: int = 12
) -> float:
    """Like recall, but a correct product near the top is worth more."""
    wanted = wanted_products(bought)
    hits = 0
    total = 0.0
    for place, product in enumerate(top_k(recommended, k), start=1):
        if product in wanted:
            hits += 1
            total += hits / place  # precision at this place
    return total / min(len(wanted), k)


def _mean_over_buyers(score, recommended: Mapping, bought: Mapping, k: int) -> float:
    scores = [
        score(recommended.get(customer, []), products, k)
        for customer, products in bought.items()
        if products
    ]
    if not scores:
        raise ValueError("no customers bought anything, so there is nothing to score")
    return sum(scores) / len(scores)


def mean_recall_at_k(recommended: Mapping, bought: Mapping, k: int) -> float:
    """Recall@k, averaged over the customers who bought something."""
    return _mean_over_buyers(recall_at_k, recommended, bought, k)


def map_at_k(recommended: Mapping, bought: Mapping, k: int = 12) -> float:
    """MAP@k: average precision, averaged over the customers who bought something."""
    return _mean_over_buyers(average_precision_at_k, recommended, bought, k)
