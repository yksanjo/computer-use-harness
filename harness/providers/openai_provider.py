from __future__ import annotations
import json

from openai import OpenAI

from harness.adapters import openai_adapter
from harness.core.types import Action, ErrorAction, State
from .base import BaseProvider, ProviderConfig

SYSTEM = """\
You are a computer use agent. Analyze the screenshot and respond with ONLY a JSON object.

Schema:
{"action": "click"|"double_click"|"type_text"|"key_combo"|"scroll"|"mouse_move"|"wait"|"done",
 "x": int, "y": int,
 "text": str,
 "keys": ["ctrl", "c"],
 "dx": int, "dy": int,
 "duration_ms": int,
 "message": str,
 "button": "left"|"right"|"middle"}

Rules: x/y required for spatial actions. text for type_text. keys for key_combo.
dy positive = scroll down. message for done. Respond with ONLY the JSON — no markdown.\
"""


class OpenAIProvider(BaseProvider):
    def __init__(self, config: ProviderConfig) -> None:
        super().__init__(config)
        self._client = OpenAI(api_key=config.api_key)

    @property
    def name(self) -> str:
        return "openai"

    def decide(self, state: State) -> Action:
        user_content = [
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{state.screenshot_b64}", "detail": "high"},
            },
            {
                "type": "text",
                "text": f"Task: {state.task}\n\nProgress: {state.summary or 'Starting.'}",
            },
        ]

        try:
            resp = self._client.chat.completions.create(
                model=self.config.model,
                messages=[
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": user_content},
                ],
                response_format={"type": "json_object"},
                max_tokens=256,
                temperature=0,
            )
        except Exception as exc:
            return ErrorAction(message=str(exc))

        try:
            args = json.loads(resp.choices[0].message.content or "{}")
            return openai_adapter.adapt(args)
        except Exception as exc:
            return ErrorAction(message=f"Parse error: {exc}")

    def notify_result(self, state: State, action: Action, screenshot_after: str) -> None:
        pass  # stateless — context comes from state.summary
