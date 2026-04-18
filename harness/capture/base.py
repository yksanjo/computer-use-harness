from typing import Protocol, runtime_checkable


@runtime_checkable
class ScreenCapturer(Protocol):
    def capture_b64(self) -> str: ...
    def close(self) -> None: ...
