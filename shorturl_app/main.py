import sqlite3
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, closing
from os import getenv
from pathlib import Path
from secrets import token_urlsafe
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from pydantic import AnyHttpUrl, BaseModel


DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "shorturl.sqlite3"
DB_PATH = Path(getenv("DATABASE_PATH", str(DEFAULT_DB_PATH)))


class ShortenInput(BaseModel):
    url: AnyHttpUrl


class ShortLink(BaseModel):
    short_id: str
    short_url: str


class LinkStats(BaseModel):
    short_id: str
    full_url: str


def get_db() -> Iterator[sqlite3.Connection]:
    with closing(
        sqlite3.connect(DB_PATH, autocommit=True, check_same_thread=False)
    ) as db:
        yield db


DatabaseDep = Annotated[sqlite3.Connection, Depends(get_db)]


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB_PATH, autocommit=True)) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS links (
                short_id TEXT PRIMARY KEY,
                full_url TEXT NOT NULL
            )
        """)

    yield


app = FastAPI(title="Short URL API", lifespan=lifespan)


@app.post("/shorten", status_code=status.HTTP_201_CREATED)
def shorten_url(payload: ShortenInput, request: Request, db: DatabaseDep) -> ShortLink:
    while True:
        short_id = token_urlsafe(6)
        inserted = db.execute(
            """
            INSERT INTO links (short_id, full_url) VALUES (?, ?)
            ON CONFLICT(short_id) DO NOTHING
            """,
            (short_id, str(payload.url)),
        ).rowcount
        if inserted:
            break

    short_url = request.url_for("redirect_to_full_url", short_id=short_id)

    return ShortLink(short_id=short_id, short_url=str(short_url))


def get_full_url(short_id: str, db: sqlite3.Connection) -> str:
    row = db.execute(
        "SELECT full_url FROM links WHERE short_id = ?", (short_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Link not found")

    return row[0]


@app.get("/stats/{short_id}")
def get_stats(short_id: str, db: DatabaseDep) -> LinkStats:
    return LinkStats(short_id=short_id, full_url=get_full_url(short_id, db))


@app.get(
    "/{short_id}",
    response_class=RedirectResponse,
    status_code=status.HTTP_302_FOUND,
)
def redirect_to_full_url(short_id: str, db: DatabaseDep) -> RedirectResponse:
    return RedirectResponse(
        get_full_url(short_id, db),
        status_code=status.HTTP_302_FOUND,
    )
