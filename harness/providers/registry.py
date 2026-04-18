from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.providers.base import BaseProvider, ProviderConfig

_REGISTRY: dict[str, str] = {
    "anthropic": "harness.providers.anthropic_provider:AnthropicProvider",
    "openai":    "harness.providers.openai_provider:OpenAIProvider",
    "gemini":    "harness.providers.gemini_provider:GeminiProvider",
}

_DEFAULTS: dict[str, str] = {
    "anthropic": "claude-sonnet-4-6",
    "openai":    "gpt-4o",
    "gemini":    "gemini-2.0-flash",
}


def get_provider(name: str, config: "ProviderConfig") -> "BaseProvider":
    """Lazy import — only the provider you use needs its SDK installed."""
    if name not in _REGISTRY:
        raise ValueError(f"Unknown provider {name!r}. Choose from: {sorted(_REGISTRY)}")
    module_path, class_name = _REGISTRY[name].split(":")
    import importlib
    cls = getattr(importlib.import_module(module_path), class_name)
    return cls(config)


def default_model(provider: str) -> str:
    return _DEFAULTS.get(provider, "")
