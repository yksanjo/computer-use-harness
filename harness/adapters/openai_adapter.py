from __future__ import annotations
from harness.core.types import (
    Action, ClickAction, DoneAction, ErrorAction, KeyAction,
    MouseMoveAction, ScrollAction, TypeAction, WaitAction,
)


def adapt(args: dict) -> Action:
    """Translate our JSON action schema (used by OpenAI and Gemini) -> canonical Action."""
    action = args.get("action", "")
    x = int(args.get("x", 0))
    y = int(args.get("y", 0))

    if action == "click":
        return ClickAction(x=x, y=y, button=args.get("button", "left"))
    if action == "double_click":
        return ClickAction(x=x, y=y, button="left", double=True)
    if action == "type_text":
        return TypeAction(text=args.get("text", ""))
    if action == "key_combo":
        return KeyAction(keys=args.get("keys", []))
    if action == "scroll":
        return ScrollAction(x=x, y=y, dx=int(args.get("dx", 0)), dy=int(args.get("dy", 3)))
    if action == "mouse_move":
        return MouseMoveAction(x=x, y=y)
    if action == "wait":
        return WaitAction(duration_ms=int(args.get("duration_ms", 500)))
    if action == "done":
        return DoneAction(message=args.get("message", ""))

    return ErrorAction(message=f"Unknown action: {action!r}")
