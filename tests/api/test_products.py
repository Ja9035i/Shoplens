"""Tests for the product API and the product loader. All products here are made up."""

import duckdb
import psycopg
import pytest
from fastapi.testclient import TestClient

from backend.api.load_products import insert_products, insert_trending, load
from backend.api.main import app, get_conn


# ---------- GET /products/{id} ----------


def test_product_page_returns_the_product(client):
    response = client.get("/products/0000000001")

    assert response.status_code == 200
    assert response.json() == {
        "article_id": "0000000001",
        "name": "Test shirt",
        "product_type": "T-shirt",
        "product_group": "Garment Upper body",
        "colour": "Black",
        "department": "Jersey",
        "description": "A plain shirt.",
    }


def test_a_missing_description_comes_back_as_null(client):
    response = client.get("/products/0000000003")

    assert response.status_code == 200
    assert response.json()["description"] is None


def test_unknown_product_is_404(client):
    response = client.get("/products/9999999999")

    assert response.status_code == 404
    assert response.json() == {"detail": "Product 9999999999 not found"}


# ---------- GET /trending ----------


def test_trending_is_in_rank_order(client):
    response = client.get("/trending")

    assert response.status_code == 200
    assert [p["article_id"] for p in response.json()] == ["0000000003", "0000000001", "0000000002"]


def test_trending_has_the_full_product_details(client):
    first = client.get("/trending").json()[0]

    assert first["name"] == "Test socks"
    assert first["colour"] == "White"


@pytest.fixture
def empty_client(conn):
    app.dependency_overrides[get_conn] = lambda: conn
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_trending_with_nothing_loaded_is_an_empty_list(empty_client):
    response = empty_client.get("/trending")

    assert response.status_code == 200
    assert response.json() == []


# ---------- the loader ----------


def make_articles_file(path):
    """A tiny copy of articles.parquet. The extra column must be ignored."""
    duckdb.execute(
        f"""
        COPY (
            SELECT * FROM (VALUES
                ('0000000001', 'Test shirt', 'T-shirt', 'Upper', 'Black', 'Jersey', 'A plain shirt.', 7),
                ('0000000002', 'Test jeans', 'Trousers', 'Lower', 'Blue', 'Denim', NULL, 8)
            ) AS t(article_id, prod_name, product_type_name, product_group_name,
                   colour_group_name, department_name, detail_desc, product_type_no)
        ) TO '{path.as_posix()}' (FORMAT parquet)
        """
    )
    return path


def test_the_loader_copies_every_product(conn, tmp_path):
    load(conn, make_articles_file(tmp_path / "articles.parquet"), ["0000000002", "0000000001"])

    rows = conn.execute("SELECT article_id, name, description FROM products ORDER BY 1").fetchall()
    assert rows == [("0000000001", "Test shirt", "A plain shirt."), ("0000000002", "Test jeans", None)]


def test_the_loader_numbers_the_trending_products_from_one(conn, tmp_path):
    load(conn, make_articles_file(tmp_path / "articles.parquet"), ["0000000002", "0000000001"])

    rows = conn.execute("SELECT rank, article_id FROM trending ORDER BY rank").fetchall()
    assert rows == [(1, "0000000002"), (2, "0000000001")]


def test_loading_twice_gives_the_same_result_not_double(conn, tmp_path):
    articles = make_articles_file(tmp_path / "articles.parquet")

    load(conn, articles, ["0000000001"])
    load(conn, articles, ["0000000001"])

    assert conn.execute("SELECT count(*) FROM products").fetchone()[0] == 2
    assert conn.execute("SELECT count(*) FROM trending").fetchone()[0] == 1


def test_a_trending_product_that_does_not_exist_is_rejected(conn, tmp_path):
    insert_products(conn, make_articles_file(tmp_path / "articles.parquet"))

    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        insert_trending(conn, ["0000000001", "0000000099"])
