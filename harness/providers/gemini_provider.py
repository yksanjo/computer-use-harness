from __future__ import annotations
import base64
from io import BytesIO

import google.generativeai as genai
from PIL import Image

from harness.adapters import openai_adapter
from harness.core.types import Action, ErrorAction, State
from .base import BaseProvider, ProviderConfig

_TOOL_SCHEMA = {
    "name": "computer_action",
    "description": "Interact with the computer screen to complete the task",
    "parameters": {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "enum": ["click", "double_click", "type_text", "key_combo",
                         "scroll", "mouse_move", "wait", "done"],
            },
            "x":           {"type": "integer"},
            "y":           {"type": "integer"},
            "text":        {"type": "string"},
            "keys":        {"type": "array", "items": {"type": "string"}},
            "dy":          {"type": "integer", "description": "Scroll ticks, positive=down"},
            "message":     {"type": "string", "description": "Result message for done"},
            "button":      {"type": "string", "enum": ["left", "right", "middle"]},
            "duration_ms": {"type": "integer"},
        },
        "required": ["action"],
    },
}


class GeminiProvider(BaseProvider):
    def __init__(self, config: ProviderConfig) -> None:
        super().__init__(config)
        genai.configure(api_key=config.api_key)
        self._model = genai.GenerativeModel(
            model_name=config.model,
            tools=[{"function_declarations": [_TOOL_SCHEMA]}],
            system_instruction=(
                "You are a computer use agent. Always call the computer_action tool. "
                "Never respond with plain text."
            ),
        )
        self._chat = self._model.start_chat()

    @property
    def name(self) -> str:
        return "gemini"

    def decide(self, state: State) -> Action:
        img_bytes = base64.b64decode(state.screenshot_b64)
        img = Image.open(BytesIO(img_bytes))

        try:
            resp = self._chat.send_message([
                img,
                f"Task: {state.task}\n\nProgress: {state.summary or 'Starting.'}",
            ])
        except Exception as exc:
            return ErrorAction(message=str(exc))

        for part in resp.parts:
            if hasattr(part, "function_call") and part.function_call:
                return openai_adapter.adapt(dict(part.function_call.args))

        text = getattr(resp, "text", "")
        return ErrorAction(message=f"No function call in response: {text[:200]}")

    def notify_result(self, state: State, action: Action, screenshot_after: str) -> None:
        pass  # Gemini chat history carries context automatically
