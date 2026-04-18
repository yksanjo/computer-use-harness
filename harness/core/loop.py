from __future__ import annotations
import time
import uuid
from datetime import datetime, timezone

from rich.console import Console
from rich.panel import Panel

from harness.capture.base import ScreenCapturer
from harness.core.types import (
    Action, DoneAction, ErrorAction, HistoryEntry, SessionMeta, State,
)
from harness.input.base import InputController
from harness.providers.base import BaseProvider
from harness.session.logger import JsonlSessionLogger

console = Console()


class SensePlanActLoop:
    """
    Robotics-style loop:
      1. SENSE  — capture screen -> state.screenshot_b64
      2. PLAN   — provider.decide(state) -> canonical Action
      3. LOG    — record intent before execution (survives crashes)
      4. ACT    — controller.execute(action)
      5. NOTIFY — provider.notify_result() (Anthropic needs tool_result turn)
      6. UPDATE — sliding history + running summary
      7. REPEAT — until DoneAction, ErrorAction, or max_steps
    """

    def __init__(
        self,
        provider: BaseProvider,
        capturer: ScreenCapturer,
        controller: InputController,
        logger: JsonlSessionLogger,
        max_steps: int = 50,
        step_delay_ms: int = 500,
    ) -> None:
        self.provider = provider
        self.capturer = capturer
        self.controller = controller
        self.logger = logger
        self.max_steps = max_steps
        self.step_delay_ms = step_delay_ms

    def run(self, task: str) -> SessionMeta:
        session_id = str(uuid.uuid4())
        state = State(
            task=task,
            max_steps=self.max_steps,
            session_id=session_id,
            provider_name=self.provider.name,
            model_name=self.provider.config.model,
        )

        meta = SessionMeta(
            session_id=session_id,
            task=task,
            provider=self.provider.name,
            model=self.provider.config.model,
            started_at=datetime.now(timezone.utc),
            display_width=self.provider.config.display_width,
            display_height=self.provider.config.display_height,
        )
        self.logger.write_meta(meta)
        console.print(Panel(
            f"[bold]Task:[/bold] {task}\n"
            f"[dim]{self.provider.name} / {self.provider.config.model} | "
            f"max {self.max_steps} steps[/dim]"
        ))

        for step in range(self.max_steps):
            state.step = step

            # 1. SENSE
            try:
                state.screenshot_b64 = self.capturer.capture_b64()
            except Exception as exc:
                console.print(f"[red]Capture failed:[/red] {exc}")
                break

            # 2. PLAN
            try:
                action: Action = self.provider.decide(state)
            except Exception as exc:
                console.print(f"[red]Provider error:[/red] {exc}")
                break

            # 3. LOG (before execution so a crash still records intent)
            entry = HistoryEntry(
                step=step,
                timestamp=datetime.now(timezone.utc),
                screenshot_b64=state.screenshot_b64,
                action=action,
            )
            self.logger.write_step(entry)

            action_label = action.type if hasattr(action, "type") else "?"
            console.print(f"  [dim]step {step + 1:02d}[/dim]  [cyan]{action_label}[/cyan]")

            # 4. TERMINATE?
            if isinstance(action, DoneAction):
                console.print(Panel(f"[green]Done:[/green] {action.message}"))
                state.done = True
                break
            if isinstance(action, ErrorAction):
                console.print(f"[red]Error:[/red] {action.message}")
                break

            # 5. ACT
            try:
                self.controller.execute(action)
            except Exception as exc:
                console.print(f"[red]Action failed:[/red] {exc}")
                break

            # 6. NOTIFY (required by Anthropic's turn structure)
            try:
                post_screenshot = self.capturer.capture_b64()
                self.provider.notify_result(state, action, post_screenshot)
            except Exception as exc:
                console.print(f"[yellow]Notify failed (continuing):[/yellow] {exc}")

            # 7. UPDATE BELIEF STATE
            state.history.append(entry)
            if len(state.history) > state.history_maxlen:
                state.history = state.history[-state.history_maxlen :]
            state.summary = self._append_summary(state, action)

            time.sleep(self.step_delay_ms / 1000)

        meta.ended_at = datetime.now(timezone.utc)
        meta.total_steps = state.step + 1
        meta.success = state.done
        self.logger.write_meta(meta)
        self.logger.close()

        return meta

    def _append_summary(self, state: State, action: Action) -> str:
        line = f"[{state.step}] {action.model_dump_json()}"
        combined = (state.summary + "\n" + line).strip()
        return combined[-600:]  # keep last ~600 chars
