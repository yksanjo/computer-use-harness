from __future__ import annotations
import base64
from io import BytesIO

import mss
from PIL import Image


class MssScreenCapturer:
    def __init__(self, monitor: int = 1) -> None:
        self._sct = mss.mss()
        self._monitor_idx = monitor

    def capture_b64(self) -> str:
        monitor = self._sct.monitors[self._monitor_idx]
        sct_img = self._sct.grab(monitor)
        img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
        buf = BytesIO()
        img.save(buf, format="PNG", optimize=True)
        return base64.b64encode(buf.getvalue()).decode()

    def close(self) -> None:
        self._sct.close()
