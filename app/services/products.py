from collections.abc import Iterator
from contextlib import contextmanager
from sqlite3 import Connection

from app.database import get_connection
from app.repositories import products as repository
from app.repositories.categories import category_exists
from app.schemas import ProductCreate
from app.services.pricing import with_final_price


class CategoryNotFoundError(Exception):
    pass


class ProductNotFoundError(Exception):
    pass


@contextmanager
def write_transaction() -> Iterator[Connection]:
    con = get_connection()
    try:
        con.execute("BEGIN IMMEDIATE")
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def get_products() -> list[dict]:
    return [with_final_price(row) for row in repository.get_all_products()]


def get_product(product_id: int) -> dict:
    row = repository.get_product_by_id(product_id)
    if row is None:
        raise ProductNotFoundError
    return with_final_price(row)


def _require_category(con: Connection, category_id: int) -> None:
    if not category_exists(con, category_id):
        raise CategoryNotFoundError


def _read_written_product(con: Connection, product_id: int) -> dict:
    row = repository.find_product_by_id(con, product_id)
    if row is None:
        raise RuntimeError("Written product could not be read")
    return with_final_price(row)


def create_product(product: ProductCreate) -> dict:
    with write_transaction() as con:
        _require_category(con, product.category_id)
        product_id = repository.insert_product(con, product)
        return _read_written_product(con, product_id)


def update_product(product_id: int, product: ProductCreate) -> dict:
    with write_transaction() as con:
        _require_category(con, product.category_id)
        if not repository.update_product(con, product_id, product):
            raise ProductNotFoundError
        return _read_written_product(con, product_id)


def delete_product(product_id: int) -> None:
    with write_transaction() as con:
        if not repository.delete_product(con, product_id):
            raise ProductNotFoundError


def get_archived_products() -> list[dict]:
    return [with_final_price(row) for row in repository.get_archived_products()]


def restore_product(product_id: int) -> dict:
    with write_transaction() as con:
        if not repository.restore_product(con, product_id):
            raise ProductNotFoundError
        return _read_written_product(con, product_id)
