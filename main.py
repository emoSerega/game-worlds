import os
import sqlite3
from contextlib import closing, asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field


class WorldInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    name: str = Field(min_length=1, max_length=80, examples=["Аркадия"])
    genre: str = Field(min_length=1, max_length=40, examples=["Фэнтези"])
    description: str = Field(min_length=1, max_length=500, examples=["Город над облаками"])
    max_players: int = Field(strict=True, ge=1, le=10000, examples=[32])


class World(WorldInput):
    id: int


def connect():
    db = sqlite3.connect(os.getenv("WORLD_DB", "worlds.db"))
    db.row_factory = sqlite3.Row
    return db


@asynccontextmanager
async def lifespan(app):
    with closing(connect()) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS worlds (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            genre TEXT NOT NULL, description TEXT NOT NULL,
            max_players INTEGER NOT NULL, name_key TEXT NOT NULL UNIQUE)""")
    yield


app = FastAPI(title="Каталог игровых миров", version="1.0.0", lifespan=lifespan,
              description="Уникальные названия без учёта регистра. PUT заменяет всю карточку.")


# Интерфейс из ЛР 7. Origin содержит только протокол, имя хоста и порт.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://emoserega.github.io",
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ],
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
    allow_private_network=True,
)


@app.get("/health", summary="Проверить доступ к базе")
def health() -> dict[str, str]:
    with closing(connect()) as db:
        db.execute("SELECT id FROM worlds LIMIT 1")
    return {"status": "ok"}


@app.get("/worlds", summary="Получить список, найти по названию или жанру")
def worlds(q: str = Query("", max_length=80), genre: str = Query("", max_length=40)) -> list[World]:
    with closing(connect()) as db:
        return [public_fields(row) for row in db.execute("SELECT * FROM worlds ORDER BY id")
                if q.strip().casefold() in row["name_key"]
                and (not genre.strip() or genre.strip().casefold() == row["genre"].casefold())]


missing = {404: {"description": "Мир не найден"}}
conflict = {409: {"description": "Название занято"}}


def public_fields(row):
    return {field: row[field] for field in World.model_fields}


def read_row(row):
    if row is None:
        raise HTTPException(404, "Мир не найден")
    return public_fields(row)


@app.get("/worlds/{world_id}", responses=missing, summary="Открыть карточку")
def get_world(world_id: int) -> World:
    with closing(connect()) as db:
        return read_row(db.execute("SELECT * FROM worlds WHERE id=?", (str(world_id),)).fetchone())


def save(data, world_id=None):
    params = (data.name, data.genre, data.description, data.max_players, data.name.casefold())
    try:
        with closing(connect()) as db, db:
            if world_id is None:
                row = db.execute("""INSERT INTO worlds(name,genre,description,max_players,name_key)
                                    VALUES(?,?,?,?,?) RETURNING *""", params).fetchone()
            else:
                row = db.execute("""UPDATE worlds SET name=?,genre=?,description=?,max_players=?,
                                    name_key=? WHERE id=? RETURNING *""", (*params, str(world_id))).fetchone()
            return read_row(row)
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "Название занято") from exc


@app.post("/worlds", status_code=201, responses=conflict, summary="Добавить мир")
def create(data: WorldInput) -> World:
    return save(data)


@app.put("/worlds/{world_id}", responses={**missing, **conflict}, summary="Заменить карточку")
def update(world_id: int, data: WorldInput) -> World:
    return save(data, world_id)


@app.delete("/worlds/{world_id}", status_code=204, responses=missing, summary="Удалить мир")
def delete(world_id: int):
    with closing(connect()) as db, db:
        if not db.execute("DELETE FROM worlds WHERE id=?", (str(world_id),)).rowcount:
            raise HTTPException(404, "Мир не найден")
