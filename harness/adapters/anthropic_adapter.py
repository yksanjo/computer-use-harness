from __future__ import annotations
from harness.core.types import (
    Action, ClickAction, DragAction, ErrorAction, KeyAction,
    MouseMoveAction, ScrollAction, ScreenshotAction, TypeAction, WaitAction,
)
from harness.input.key_map import normalize_key_string


def adapt(tool_input: dict) -> Action:
    """Translate Anthropic computer tool input -> canonical Action."""
    action = tool_input.get("action", "")

    if action == "screenshot":
        return ScreenshotAction()

    if action in ("click", "left_click"):
        coord = tool_input.get("coordinate", [0, 0])
        return ClickAction(x=coord[0], y=coord[1], button="left")

    if action == "double_click":
        coord = tool_input.get("coordinate", [0, 0])
        return ClickAction(x=coord[0], y=coord[1], button="left", double=True)

    if action == "right_click":
        coord = tool_input.get("coordinate", [0, 0])
        return ClickAction(x=coord[0], y=coord[1], button="right")

    if action == "middle_click":
        coord = tool_input.get("coordinate", [0, 0])
        return ClickAction(x=coord[0], y=coord[1], button="middle")

    if action == "mouse_move":
        coord = tool_input.get("coordinate", [0, 0])
        return MouseMoveAction(x=coord[0], y=coord[1])

    if action == "left_click_drag":
        start = tool_input.get("start_coordinate", [0, 0])
        end = tool_input.get("coordinate", [0, 0])
        return DragAction(start_x=start[0], start_y=start[1], end_x=end[0], end_y=end[1])

    if action == "type":
        return TypeAction(text=tool_input.get("text", ""))

    if action == "key":
        raw = tool_input.get("text", "")
        return KeyAction(keys=normalize_key_string(raw))

    if action == "scroll":
        coord = tool_input.get("coordinate", [0, 0])
        direction = tool_input.get("direction", "down")
        amount = int(tool_input.get("amount", 3))
        dy = amount if direction == "down" else (-amount if direction == "up" else 0)
        dx = amount if direction == "right" else (-amount if direction == "left" else 0)
        return ScrollAction(x=coord[0], y=coord[1], dx=dx, dy=dy)

    return ErrorAction(message=f"Unknown Anthropic action: {action!r}")
