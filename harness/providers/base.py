from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from harness.core.types import Action, State


@dataclass
class ProviderConfig:
    api_key: str
    model: str
    display_width: int = 1366
    display_height: int = 768
    max_tokens: int = 4096
    temperature: float = 0.0
    extra: dict[str, Any] = field(default_factory=dict)


class BaseProvider(ABC):
    def __init__(self, config: ProviderConfig) -> None:
        self.config = config

    @abstractmethod
    def decide(self, state: State) -> Action:
        """Receive current State, return one canonical Action."""
        ...

    @abstractmethod
    def notify_result(self, state: State, action: Action, screenshot_after: str) -> None:
        """Called after action executes with post-action screenshot."""
        ...

    @property
    @abstractmethod
    def name(self) -> str: ...
