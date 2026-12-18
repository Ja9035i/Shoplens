"""The ShopLens API.

Run from the project folder:  uvicorn backend.api.main:app --port 8000
Then open http://127.0.0.1:8000/docs to try it in the browser.
"""

from collections.abc import Iterator

import psycopg
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel

from backend.api import db

app = FastAPI(title="ShopLens API")


class Product(BaseModel):
    """What one product looks like in the answer."""

    article_id: str
    name: str
    product_type: str
    product_group: str
    colour: str
    department: str
    description: str | None  # some products have no description


def get_conn() -> Iterator[psycopg.Connection]:
    """Open a database connection for one request and close it afterwards."""
    with db.connect() as conn:
        yield conn


@app.get("/products/{article_id}", response_model=Product)
def read_product(article_id: str, conn: psycopg.Connection = Depends(get_conn)):
    product = db.get_product(conn, article_id)
    if product is None:
        raise HTTPException(status_code=404, detail=f"Product {article_id} not found")
    return product


@app.get("/trending", response_model=list[Product])
def read_trending(conn: psycopg.Connection = Depends(get_conn)):
    return db.get_trending(conn)
