from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

from pokemon.core.game import Game
from pokemon.core.brain import BattleBrain
from langchain_groq import ChatGroq

app = FastAPI(title="Aethermon", version="0.1.0")
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

_game: Game | None = None
_brain: BattleBrain | None = None


def _get_llm():
    return ChatGroq(
        model=os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile"),
        temperature=0,
    )


def _get_game() -> Game:
    global _game, _brain
    if _game is None:
        _brain = BattleBrain(llm=_get_llm())
        _game = Game()
        _game._brain = _brain
    return _game


@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    index = STATIC_DIR / "index.html"
    if index.exists():
        return index.read_text(encoding="utf-8")
    return HTMLResponse("<h1>Aethermon</h1>")


@app.get("/state")
async def get_state():
    return _get_game().state.to_dict()


class MoveReq(BaseModel):
    direction: str


@app.post("/move")
async def move_player(req: MoveReq):
    return _get_game().move_player(req.direction)


class ActionReq(BaseModel):
    action: str
    move_idx: int = 0
    species_choice: str = ""
    target_idx: int = 0


@app.post("/battle")
async def battle_action(req: ActionReq):
    return _get_game().battle_action(req.action, req.move_idx, req.species_choice)


@app.post("/dialogue")
async def advance_dialogue():
    return _get_game().advance_dialogue()


class ItemReq(BaseModel):
    item: str
    target_idx: int = 0


@app.post("/item")
async def use_item(req: ItemReq):
    return _get_game().use_item(req.item, req.target_idx)


@app.post("/reset")
async def reset_game():
    global _game
    _game = None
    return {"status": "reset"}
