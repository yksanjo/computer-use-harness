from __future__ import annotations
import time

from pynput import keyboard, mouse

from harness.core.types import (
    Action, ClickAction, DoneAction, DragAction, ErrorAction,
    KeyAction, MouseMoveAction, ScreenshotAction, ScrollAction,
    TypeAction, WaitAction,
)
from .key_map import to_pynput_key


class PynputController:
    def __init__(self) -> None:
        self._kb = keyboard.Controller()
        self._mouse = mouse.Controller()

    def execute(self, action: Action) -> None:
        if isinstance(action, ClickAction):
            self._mouse.position = (action.x, action.y)
            time.sleep(0.05)
            btn = {
                "left": mouse.Button.left,
                "right": mouse.Button.right,
                "middle": mouse.Button.middle,
            }[action.button]
            self._mouse.click(btn, 2 if action.double else 1)

        elif isinstance(action, MouseMoveAction):
            self._mouse.position = (action.x, action.y)

        elif isinstance(action, DragAction):
            self._mouse.position = (action.start_x, action.start_y)
            time.sleep(0.1)
            self._mouse.press(mouse.Button.left)
            time.sleep(0.1)
            self._mouse.position = (action.end_x, action.end_y)
            time.sleep(0.1)
            self._mouse.release(mouse.Button.left)

        elif isinstance(action, TypeAction):
            self._kb.type(action.text)

        elif isinstance(action, KeyAction):
            keys = [to_pynput_key(k) for k in action.keys]
            if len(keys) == 1:
                self._kb.press(keys[0])
                self._kb.release(keys[0])
            else:
                for k in keys[:-1]:
                    self._kb.press(k)
                self._kb.press(keys[-1])
                self._kb.release(keys[-1])
                for k in reversed(keys[:-1]):
                    self._kb.release(k)

        elif isinstance(action, ScrollAction):
            self._mouse.position = (action.x, action.y)
            self._mouse.scroll(action.dx, -action.dy)  # pynput: positive y = up

        elif isinstance(action, WaitAction):
            time.sleep(action.duration_ms / 1000)

        elif isinstance(action, (ScreenshotAction, DoneAction, ErrorAction)):
            pass

    def stop(self) -> None:
        pass
