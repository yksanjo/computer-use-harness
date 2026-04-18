from __future__ import annotations
import json
import time
from pathlib import Path
from typing import Generator

from harness.core.types import HistoryEntry
from harness.input.dry_run_controller import DryRunController
from harness.input.pynput_controller import PynputController


class SessionReplayer:
    """
    Reads a .jsonl session file and re-executes each action.

    Coordinates are replayed exactly as recorded — layout changes between
    record and replay will cause actions to target wrong elements.
    Use --dry-run to preview without executing.
    """

    def __init__(self, session_path: Path, dry_run: bool = False) -> None:
        self._path = session_path
        self._controller = DryRunController() if dry_run else PynputController()

    def replay(self, speed: float = 1.0, start_step: int = 0) -> None:
        for entry in self._iter_steps():
            if entry.step < start_step:
                continue
            print(f"[step {entry.step:02d}] {entry.action.model_dump_json()}")
            self._controller.execute(entry.action)
            time.sleep(0.5 / max(speed, 0.1))

    def _iter_steps(self) -> Generator[HistoryEntry, None, None]:
        with self._path.open("r", encoding="utf-8") as fh:
            for line in fh:
                obj = json.loads(line)
                if obj.get("type") == "step":
                    yield HistoryEntry.model_validate(obj)
