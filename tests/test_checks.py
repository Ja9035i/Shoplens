"""Tests for the data quality checks. All rows here are made up."""

import pytest

from ml.prepare.checks import DataQualityError, check
from ml.prepare.load import convert_all

GOOD = {
    "articles": (
        "article_id,product_code,detail_desc\n"
        "0108775015,0108775,A strap top\n"
        "0108775044,0108775,\n"
    ),
    "customers": "customer_id,age\nabc123,25\ndef456,\n",
    "transactions_train": (
        "t_dat,customer_id,article_id,price,sales_channel_id\n"
        "2020-09-01,abc123,0108775015,0.05,2\n"
        "2020-09-02,def456,0108775044,0.02,1\n"
        "2020-09-02,def456,0108775044,0.02,1\n"
    ),
}


def build(tmp_path, **changed):
    """Write the sample as Parquet, with any table swapped for a broken one."""
    raw = tmp_path / "raw"
    raw.mkdir()
    for name, text in {**GOOD, **changed}.items():
        (raw / f"{name}.csv").write_text(text, encoding="utf-8")
    convert_all(raw, tmp_path / "processed")
    return tmp_path / "processed"


def test_good_data_passes_and_writes_a_report(tmp_path):
    report = tmp_path / "report.md"

    check(build(tmp_path), report)

    text = report.read_text(encoding="utf-8")
    assert "Result: PASS" in text
    assert "| articles | detail_desc | 1 |" in text
    assert "| customers | age | 1 |" in text
    assert "2020-09-01 to 2020-09-02" in text


def test_repeated_purchases_are_reported_but_allowed(tmp_path):
    report = tmp_path / "report.md"

    check(build(tmp_path), report)

    assert "| Repeated purchase rows | 1 | info |" in report.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    "table, old, new, problem",
    [
        ("articles", "0108775044,", "0108775015,", "Duplicate article_id"),
        ("customers", "def456,\n", "def456,\nabc123,30\n", "Duplicate customer_id"),
        ("transactions_train", "abc123,0108775015", "abc123,0999999999", "Unknown article_id"),
        ("transactions_train", "abc123,0108775015", "nobody,0108775015", "Unknown customer_id"),
        ("transactions_train", "0.05,2", "0.05,7", "Unknown sales channel"),
        ("transactions_train", "2020-09-01", "2030-01-01", "Dates outside"),
        ("transactions_train", "0.05", "-0.05", "Price of zero or less"),
        ("transactions_train", "0.05", "", "Empty required values"),
    ],
)
def test_bad_data_stops_the_run(tmp_path, table, old, new, problem):
    processed = build(tmp_path, **{table: GOOD[table].replace(old, new, 1)})
    report = tmp_path / "report.md"

    with pytest.raises(DataQualityError, match=problem):
        check(processed, report)

    # The report is still written, so you can see what went wrong.
    assert "Result: FAIL" in report.read_text(encoding="utf-8")


def test_missing_parquet_file_says_what_to_run(tmp_path):
    with pytest.raises(FileNotFoundError, match="ml.prepare.load"):
        check(tmp_path, tmp_path / "report.md")
