from __future__ import annotations
import json
from datetime import datetime, timezone
from pathlib import Path

from harness.core.types import HistoryEntry, SessionMeta


class JsonlSessionLogger:
    """
    Writes one .jsonl file per session.
    Line format: {"type": "meta"|"step", ...fields}

    meta appears at start and end (end has ended_at + success filled).
    Steps are appended immediately — a mid-session crash produces a valid
    partial file that SessionReplayer can still read.
    """

    def __init__(self, output_dir: Path, session_id: str) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        self._path = output_dir / f"session_{ts}_{session_id[:8]}.jsonl"
        self._fh = self._path.open("a", encoding="utf-8")

    def write_meta(self, meta: SessionMeta) -> None:
        self._append({"type": "meta", **meta.model_dump(mode="json")})

    def write_step(self, entry: HistoryEntry) -> None:
        self._append({"type": "step", **entry.model_dump(mode="json")})

    def close(self) -> None:
        self._fh.close()

    @property
    def path(self) -> Path:
        return self._path

    def _append(self, obj: dict) -> None:
        self._fh.write(json.dumps(obj, default=str) + "\n")
        self._fh.flush()
