from __future__ import annotations
from datetime import datetime
from typing import Annotated, Literal, Union
from pydantic import BaseModel, Field


# ── Canonical Action Schema ────────────────────────────────────────────────

class ScreenshotAction(BaseModel):
    type: Literal["screenshot"] = "screenshot"


class ClickAction(BaseModel):
    type: Literal["click"] = "click"
    x: int
    y: int
    button: Literal["left", "right", "middle"] = "left"
    double: bool = False


class MouseMoveAction(BaseModel):
    type: Literal["mouse_move"] = "mouse_move"
    x: int
    y: int


class DragAction(BaseModel):
    type: Literal["drag"] = "drag"
    start_x: int
    start_y: int
    end_x: int
    end_y: int


class TypeAction(BaseModel):
    type: Literal["type_text"] = "type_text"
    text: str


class KeyAction(BaseModel):
    type: Literal["key_combo"] = "key_combo"
    # Normalized names: "ctrl", "shift", "alt", "cmd", "Return", "Tab", "a"
    keys: list[str]


class ScrollAction(BaseModel):
    type: Literal["scroll"] = "scroll"
    x: int
    y: int
    dx: int = 0
    dy: int = 3  # positive = down


class WaitAction(BaseModel):
    type: Literal["wait"] = "wait"
    duration_ms: int = 500


class DoneAction(BaseModel):
    type: Literal["done"] = "done"
    message: str = ""


class ErrorAction(BaseModel):
    type: Literal["error"] = "error"
    message: str


Action = Annotated[
    Union[
        ScreenshotAction,
        ClickAction,
        MouseMoveAction,
        DragAction,
        TypeAction,
        KeyAction,
        ScrollAction,
        WaitAction,
        DoneAction,
        ErrorAction,
    ],
    Field(discriminator="type"),
]


# ── History / Belief State ─────────────────────────────────────────────────

class HistoryEntry(BaseModel):
    step: int
    timestamp: datetime
    screenshot_b64: str
    action: Action
    reasoning: str = ""


class State(BaseModel):
    task: str
    step: int = 0
    max_steps: int = 50
    screenshot_b64: str = ""
    history: list[HistoryEntry] = Field(default_factory=list)
    history_maxlen: int = 5
    summary: str = ""
    session_id: str = ""
    provider_name: str = ""
    model_name: str = ""
    done: bool = False


# ── Session metadata ───────────────────────────────────────────────────────

class SessionMeta(BaseModel):
    session_id: str
    task: str
    provider: str
    model: str
    started_at: datetime
    ended_at: datetime | None = None
    total_steps: int = 0
    success: bool = False
    display_width: int = 1366
    display_height: int = 768
