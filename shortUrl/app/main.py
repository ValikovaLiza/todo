import os
import secrets
import sqlite3
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import AnyHttpUrl, BaseModel

DATA_DIR = os.getenv("DATA_DIR", "/app/data")
DB_PATH = os.path.join(DATA_DIR, "shorturl.db")


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    os.makedirs(DATA_DIR, exist_ok=True)
    with get_conn() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS links (
                short_id TEXT PRIMARY KEY,
                full_url TEXT NOT NULL,
                created_at TEXT NOT NULL
            )"""
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="Short URL Service", lifespan=lifespan)


class ShortenRequest(BaseModel):
    url: AnyHttpUrl


class ShortenResponse(BaseModel):
    short_id: str
    short_url: str
    full_url: str


@app.post("/shorten", response_model=ShortenResponse, status_code=201)
def shorten(data: ShortenRequest, request: Request):
    full_url = str(data.url)
    with get_conn() as conn:
        row = conn.execute(
            "SELECT short_id FROM links WHERE full_url = ?", (full_url,)
        ).fetchone()
        if row:
            short_id = row["short_id"]
        else:
            while True:
                short_id = secrets.token_urlsafe(5)
                if not conn.execute(
                    "SELECT 1 FROM links WHERE short_id = ?", (short_id,)
                ).fetchone():
                    break
            conn.execute(
                "INSERT INTO links (short_id, full_url, created_at) VALUES (?, ?, ?)",
                (short_id, full_url, datetime.now(timezone.utc).isoformat()),
            )
    base = str(request.base_url).rstrip("/")
    return ShortenResponse(
        short_id=short_id, short_url=f"{base}/{short_id}", full_url=full_url
    )


@app.get("/stats/{short_id}")
def stats(short_id: str):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM links WHERE short_id = ?", (short_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Short link not found")
    return JSONResponse(
        content={
            "short_id": row["short_id"],
            "full_url": row["full_url"],
            "created_at": row["created_at"],
        },
        headers={"Content-Disposition": f'attachment; filename="{short_id}.json"'},
    )


@app.get("/{short_id}")
def redirect(short_id: str):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT full_url FROM links WHERE short_id = ?", (short_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(404, "Short link not found")
    return RedirectResponse(row["full_url"], status_code=307)