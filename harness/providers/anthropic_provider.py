from __future__ import annotations
import anthropic as sdk

from harness.adapters import anthropic_adapter
from harness.core.types import Action, DoneAction, ErrorAction, State
from .base import BaseProvider, ProviderConfig

COMPUTER_TOOL_VERSION = "computer_20241022"
BETA_FLAG = "computer-use-2024-10-22"


class AnthropicProvider(BaseProvider):
    """
    Uses the Anthropic computer_20241022 beta tool.
    Maintains its own _messages list — required by Anthropic's strict turn structure.
    notify_result() appends the tool_result turn that must follow every tool_use.
    """

    def __init__(self, config: ProviderConfig) -> None:
        super().__init__(config)
        self._client = sdk.Anthropic(api_key=config.api_key)
        self._messages: list[dict] = []
        self._last_tool_use_id: str | None = None

    @property
    def name(self) -> str:
        return "anthropic"

    def decide(self, state: State) -> Action:
        self._messages.append({
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": state.screenshot_b64,
                    },
                },
                {"type": "text", "text": self._prompt(state)},
            ],
        })

        # Sliding window to bound token cost.
        # Must not start with a tool_result — that would be invalid without a preceding tool_use.
        if len(self._messages) > 10:
            trimmed = self._messages[-10:]
            # Walk forward until we find a user turn that is NOT a tool_result
            for i, msg in enumerate(trimmed):
                content = msg.get("content", [])
                is_tool_result = (
                    msg.get("role") == "user"
                    and isinstance(content, list)
                    and any(c.get("type") == "tool_result" for c in content)
                )
                if not is_tool_result:
                    trimmed = trimmed[i:]
                    break
            self._messages = trimmed

        try:
            response = self._client.beta.messages.create(
                model=self.config.model,
                max_tokens=self.config.max_tokens,
                tools=[{
                    "type": COMPUTER_TOOL_VERSION,
                    "name": "computer",
                    "display_width_px": self.config.display_width,
                    "display_height_px": self.config.display_height,
                }],
                messages=self._messages,
                betas=[BETA_FLAG],
            )
        except Exception as exc:
            return ErrorAction(message=str(exc))

        for block in response.content:
            if block.type == "tool_use" and block.name == "computer":
                self._last_tool_use_id = block.id
                self._messages.append({"role": "assistant", "content": response.content})
                return anthropic_adapter.adapt(block.input)

        # Text-only response means the model thinks it's done
        text = " ".join(
            getattr(b, "text", "") for b in response.content
        ).strip()
        return DoneAction(message=text or "task complete")

    def notify_result(self, state: State, action: Action, screenshot_after: str) -> None:
        if self._last_tool_use_id is None:
            return
        self._messages.append({
            "role": "user",
            "content": [{
                "type": "tool_result",
                "tool_use_id": self._last_tool_use_id,
                "content": [{
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": screenshot_after,
                    },
                }],
            }],
        })
        self._last_tool_use_id = None

    def _prompt(self, state: State) -> str:
        parts = [f"Task: {state.task}"]
        if state.summary:
            parts.append(f"Progress: {state.summary}")
        parts.append(
            "Use the computer tool to take the next action. "
            "When the task is fully complete, do not call any tool — just reply with text."
        )
        return "\n\n".join(parts)
