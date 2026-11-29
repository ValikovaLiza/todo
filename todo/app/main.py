import os
import sqlite3
from contextlib import asynccontextmanager, contextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

DATA_DIR = os.getenv("DATA_DIR", "/app/data")
DB_PATH = os.path.join(DATA_DIR, "todo.db")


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
            """CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT,
                completed INTEGER NOT NULL DEFAULT 0
            )"""
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="ToDo Service", lifespan=lifespan)


class ItemCreate(BaseModel):
    title: str
    description: Optional[str] = None
    completed: bool = False


class Item(ItemCreate):
    id: int


def row_to_item(row) -> Item:
    return Item(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        completed=bool(row["completed"]),
    )


@app.post("/items", response_model=Item, status_code=201)
def create_item(data: ItemCreate):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO items (title, description, completed) VALUES (?, ?, ?)",
            (data.title, data.description, int(data.completed)),
        )
        row = conn.execute("SELECT * FROM items WHERE id = ?", (cur.lastrowid,)).fetchone()
    return row_to_item(row)


@app.get("/items", response_model=list[Item])
def list_items():
    with get_conn() as conn:
        rows = conn.execute("SELECT * FROM items ORDER BY id").fetchall()
    return [row_to_item(r) for r in rows]


@app.get("/items/{item_id}", response_model=Item)
def get_item(item_id: int):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Item not found")
    return row_to_item(row)


@app.put("/items/{item_id}", response_model=Item)
def update_item(item_id: int, data: ItemCreate):
    with get_conn() as conn:
        cur = conn.execute(
            "UPDATE items SET title = ?, description = ?, completed = ? WHERE id = ?",
            (data.title, data.description, int(data.completed), item_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(404, "Item not found")
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return row_to_item(row)


@app.delete("/items/{item_id}", status_code=204)
def delete_item(item_id: int):
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Item not found")
    return Response(status_code=204)