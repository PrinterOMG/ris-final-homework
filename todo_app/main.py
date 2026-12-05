import sqlite3
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, closing
from os import getenv
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Response, status
from pydantic import BaseModel, StringConstraints


DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "todo.sqlite3"
DB_PATH = Path(getenv("DATABASE_PATH", str(DEFAULT_DB_PATH)))


class ItemInput(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    description: str | None = None
    completed: bool = False


class Item(ItemInput):
    id: int


def connect() -> sqlite3.Connection:
    db = sqlite3.connect(DB_PATH, autocommit=True, check_same_thread=False)
    db.row_factory = sqlite3.Row

    return db


def get_db() -> Iterator[sqlite3.Connection]:
    with closing(connect()) as db:
        yield db


DatabaseDep = Annotated[sqlite3.Connection, Depends(get_db)]


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect()) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed INTEGER NOT NULL DEFAULT 0
            )
        """)

    yield


app = FastAPI(title="ToDo API", lifespan=lifespan)


def item_from_row(row: sqlite3.Row | None) -> Item:
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")

    return Item.model_validate(dict(row))


@app.post("/items", status_code=status.HTTP_201_CREATED)
def create_item(item: ItemInput, db: DatabaseDep) -> Item:
    row = db.execute(
        """
        INSERT INTO items (title, description, completed) VALUES (?, ?, ?)
        RETURNING id, title, description, completed
        """,
        (item.title, item.description, item.completed),
    ).fetchone()

    return item_from_row(row)


@app.get("/items")
def list_items(db: DatabaseDep) -> list[Item]:
    rows = db.execute(
        "SELECT id, title, description, completed FROM items ORDER BY id"
    ).fetchall()

    return [item_from_row(row) for row in rows]


@app.get("/items/{item_id}")
def get_item(item_id: int, db: DatabaseDep) -> Item:
    row = db.execute(
        "SELECT id, title, description, completed FROM items WHERE id = ?",
        (item_id,),
    ).fetchone()

    return item_from_row(row)


@app.put("/items/{item_id}")
def update_item(item_id: int, item: ItemInput, db: DatabaseDep) -> Item:
    row = db.execute(
        """
        UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ?
        RETURNING id, title, description, completed
        """,
        (item.title, item.description, item.completed, item_id),
    ).fetchone()

    return item_from_row(row)


@app.delete(
    "/items/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def delete_item(item_id: int, db: DatabaseDep) -> None:
    deleted = db.execute("DELETE FROM items WHERE id = ?", (item_id,)).rowcount

    if not deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")
