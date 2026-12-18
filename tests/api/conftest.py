"""Shared setup for the API tests.

These tests need the database running:  docker compose up -d db
They use their own database, shoplens_test, so the real products are never touched.
All products here are made up.
"""

import psycopg
import pytest
from fastapi.testclient import TestClient

from backend.api.db import connect
from backend.api.load_products import create_tables
from backend.api.main import app, get_conn

TEST_DB = "shoplens_test"

# (article_id, name, product_type, product_group, colour, department, description)
MADE_UP_PRODUCTS = [
    ("0000000001", "Test shirt", "T-shirt", "Garment Upper body", "Black", "Jersey", "A plain shirt."),
    ("0000000002", "Test jeans", "Trousers", "Garment Lower body", "Blue", "Denim", "Slim jeans."),
    ("0000000003", "Test socks", "Socks", "Socks & Tights", "White", "Basics", None),
]


@pytest.fixture(scope="session", autouse=True)
def test_database():
    """Create an empty shoplens_test database before the tests and drop it after."""
    try:
        admin = connect(autocommit=True)
    except psycopg.OperationalError as error:
        pytest.fail(f"The database is not running. Start it with: docker compose up -d db\n{error}")
    with admin:
        admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB}")
        admin.execute(f"CREATE DATABASE {TEST_DB}")
    yield
    with connect(autocommit=True) as admin:
        admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")


@pytest.fixture
def conn():
    """A connection to the test database with fresh, empty tables."""
    with connect(TEST_DB) as connection:
        create_tables(connection)
        yield connection


@pytest.fixture
def shop(conn):
    """The three made-up products, with socks, shirt, jeans as the trending order."""
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO products VALUES (%s, %s, %s, %s, %s, %s, %s)", MADE_UP_PRODUCTS
        )
        cur.executemany(
            "INSERT INTO trending VALUES (%s, %s)",
            [(1, "0000000003"), (2, "0000000001"), (3, "0000000002")],
        )
    conn.commit()
    return conn


@pytest.fixture
def client(shop):
    """A test browser for the API that uses the test database."""
    app.dependency_overrides[get_conn] = lambda: shop
    yield TestClient(app)
    app.dependency_overrides.clear()
