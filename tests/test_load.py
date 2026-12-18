"""Tests for turning the CSV files into Parquet. All rows here are made up."""

import duckdb
import pytest

from ml.prepare.load import convert_all

ARTICLES = (
    "article_id,product_code,prod_name,detail_desc\n"
    '0108775015,0108775,Strap top,"A description\nover two lines, with a comma."\n'
    "0108775044,0108775,Strap top,Short text\n"
)
CUSTOMERS = "customer_id,age\nabc123,25\ndef456,\n"
TRANSACTIONS = (
    "t_dat,customer_id,article_id,price,sales_channel_id\n"
    "2020-09-01,abc123,0108775015,0.05,2\n"
    "2020-09-02,def456,0108775044,0.02,1\n"
    "2020-09-02,def456,0108775044,0.02,1\n"
)


@pytest.fixture
def raw_dir(tmp_path):
    folder = tmp_path / "raw"
    folder.mkdir()
    (folder / "articles.csv").write_text(ARTICLES, encoding="utf-8")
    (folder / "customers.csv").write_text(CUSTOMERS, encoding="utf-8")
    (folder / "transactions_train.csv").write_text(TRANSACTIONS, encoding="utf-8")
    return folder


def query(path, sql):
    return duckdb.execute(sql, [str(path)]).fetchall()


def test_row_counts_match(raw_dir, tmp_path):
    counts = convert_all(raw_dir, tmp_path / "processed")

    assert counts == {
        "articles": (2, 2),
        "customers": (2, 2),
        "transactions_train": (3, 3),
    }


def test_ids_stay_text_with_leading_zeros(raw_dir, tmp_path):
    out = tmp_path / "processed"
    convert_all(raw_dir, out)

    rows = query(
        out / "articles.parquet",
        "SELECT article_id, product_code, typeof(article_id) "
        "FROM read_parquet(?) ORDER BY article_id",
    )

    assert rows[0] == ("0108775015", "0108775", "VARCHAR")


def test_purchase_dates_and_prices_have_real_types(raw_dir, tmp_path):
    out = tmp_path / "processed"
    convert_all(raw_dir, out)

    types = query(
        out / "transactions_train.parquet",
        "SELECT typeof(t_dat), typeof(price) FROM read_parquet(?) LIMIT 1",
    )

    assert types == [("DATE", "DOUBLE")]


def test_missing_file_stops_before_writing_anything(raw_dir, tmp_path):
    (raw_dir / "customers.csv").unlink()

    with pytest.raises(FileNotFoundError, match="customers.csv"):
        convert_all(raw_dir, tmp_path / "processed")

    assert not (tmp_path / "processed").exists()
