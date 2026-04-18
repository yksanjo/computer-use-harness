from __future__ import annotations
from pynput import keyboard

# Maps xdotool/Anthropic key names to pynput Keys
_KEY_MAP: dict[str, keyboard.Key] = {
    "Return":    keyboard.Key.enter,
    "Escape":    keyboard.Key.esc,
    "Tab":       keyboard.Key.tab,
    "BackSpace": keyboard.Key.backspace,
    "Delete":    keyboard.Key.delete,
    "Up":        keyboard.Key.up,
    "Down":      keyboard.Key.down,
    "Left":      keyboard.Key.left,
    "Right":     keyboard.Key.right,
    "Home":      keyboard.Key.home,
    "End":       keyboard.Key.end,
    "Page_Up":   keyboard.Key.page_up,
    "Page_Down": keyboard.Key.page_down,
    "space":     keyboard.Key.space,
    "ctrl":      keyboard.Key.ctrl,
    "shift":     keyboard.Key.shift,
    "alt":       keyboard.Key.alt,
    "cmd":       keyboard.Key.cmd,
    "super":     keyboard.Key.cmd,
    "F1":        keyboard.Key.f1,
    "F2":        keyboard.Key.f2,
    "F3":        keyboard.Key.f3,
    "F4":        keyboard.Key.f4,
    "F5":        keyboard.Key.f5,
    "F6":        keyboard.Key.f6,
    "F7":        keyboard.Key.f7,
    "F8":        keyboard.Key.f8,
    "F9":        keyboard.Key.f9,
    "F10":       keyboard.Key.f10,
    "F11":       keyboard.Key.f11,
    "F12":       keyboard.Key.f12,
}


def normalize_key_string(raw: str) -> list[str]:
    """Split "ctrl+c" -> ["ctrl", "c"]."""
    return [k.strip() for k in raw.split("+") if k.strip()]


def to_pynput_key(key: str) -> keyboard.Key | keyboard.KeyCode:
    if key in _KEY_MAP:
        return _KEY_MAP[key]
    if len(key) == 1:
        return keyboard.KeyCode.from_char(key)
    try:
        return keyboard.Key[key.lower()]
    except KeyError:
        return keyboard.KeyCode.from_char(key)
