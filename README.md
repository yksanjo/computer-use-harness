# computer-use-harness

A model-agnostic computer use agent built on a robotics-style **sense → plan → act** loop.

![demo](docs/demo.svg)

Swap providers (Anthropic, OpenAI, Gemini) without touching the loop. Record every session. Replay any session. Keep API keys encrypted at rest.

```
screen ──► MssScreenCapturer ──► State ──► [Provider] ──► Action ──► PynputController
                                               ▲                            │
                                               └──── post-action screenshot ┘
```

---

## Why this exists

Existing computer use harnesses are model-specific and retrofitted from chat agents. This one is designed ground-up for computer use — drawing from decades of robotics research that already solved the core problems: perception → planning → actuation, belief state management, and session replay.

> "We are about to see models that are truly good for non-CLI computer use, and not a single harness is ready."
> — @PhiloGroves

This is the harness.

---

## Features

- **Model-agnostic** — one canonical `Action` schema, one loop, three provider adapters
- **Robotics loop** — explicit sense → plan → act cycle with configurable step delay
- **Sliding belief state** — last N screenshots + running summary, not raw unbounded context
- **Encrypted vault** — PBKDF2HMAC + Fernet; API keys never touch disk in plaintext
- **JSONL session logs** — intent recorded before execution; partial sessions survive crashes
- **Full session replay** — exact-coordinate replay with `--dry-run` preview
- **Permission checker** — `harness check` tells you exactly what macOS permissions are missing

---

## Installation

```bash
git clone https://github.com/yksanjo/computer-use-harness
cd computer-use-harness

# Core + your provider(s)
pip install -e ".[anthropic]"        # Claude
pip install -e ".[openai]"           # GPT-4o
pip install -e ".[anthropic,openai]" # both
```

### macOS permissions (required before first run)

Two permissions are needed — `harness check` tells you which are missing:

| Permission | Where |
|---|---|
| Screen Recording | System Settings → Privacy & Security → Screen Recording |
| Accessibility | System Settings → Privacy & Security → Accessibility |

---

## Quick start

```bash
# 1. Store your API key (encrypted)
harness vault set anthropic_api_key

# 2. Verify permissions
harness check

# 3. Run an agent
harness run "open Safari and search for the weather in Tokyo"

# 4. Dry-run (plan only, no actions executed)
harness run "fill out the contact form" --provider openai --dry-run

# 5. Replay a session
harness replay sessions/session_20260418_012305_abc12345.jsonl --dry-run
```

---

## Providers

| Provider | Default model | Notes |
|---|---|---|
| `anthropic` | `claude-sonnet-4-6` | Native `computer_20241022` beta tool; stateful conversation |
| `openai` | `gpt-4o` | JSON mode + image input; stateless (summary carries context) |
| `gemini` | `gemini-2.0-flash` | Function calling + image input; stateful chat session |

Override the model:

```bash
harness run "task" --provider anthropic --model claude-opus-4-7
harness run "task" --provider openai --model gpt-4o
```

---

## CLI reference

```
harness run TASK [OPTIONS]
  --provider, -p    anthropic | openai | gemini  (default: anthropic)
  --model, -m       Model name override
  --max-steps       Max loop iterations           (default: 50)
  --sessions-dir    Where to write JSONL logs     (default: ./sessions)
  --dry-run         Plan but don't execute
  --width / --height  Display size in px          (default: 1366 × 768)
  --step-delay      Milliseconds between steps    (default: 500)

harness vault set KEY [VALUE]
harness vault get KEY
harness vault list
harness vault delete KEY

harness replay SESSION_FILE [--speed 2.0] [--start-step 5] [--dry-run]

harness check
```

---

## Architecture

```
computer-use-harness/
├── harness/
│   ├── core/
│   │   ├── types.py          # Canonical Action union + State + SessionMeta
│   │   └── loop.py           # SensePlanActLoop — the orchestrator
│   ├── capture/
│   │   └── mss_capturer.py   # Screen capture via mss (C-level on macOS, ~10ms)
│   ├── providers/
│   │   ├── base.py           # BaseProvider ABC + ProviderConfig
│   │   ├── anthropic_provider.py
│   │   ├── openai_provider.py
│   │   ├── gemini_provider.py
│   │   └── registry.py       # Lazy import factory — only installed SDKs loaded
│   ├── adapters/
│   │   ├── anthropic_adapter.py  # Anthropic tool input → canonical Action
│   │   └── openai_adapter.py     # JSON schema → canonical Action (OpenAI + Gemini)
│   ├── input/
│   │   ├── pynput_controller.py  # Mouse + keyboard via pynput
│   │   ├── dry_run_controller.py # Prints actions, no execution
│   │   └── key_map.py            # xdotool / Anthropic key names → pynput
│   ├── vault/
│   │   └── vault.py          # PBKDF2HMAC + Fernet encrypted credential store
│   ├── session/
│   │   ├── logger.py         # JSONL writer (append, flush per step)
│   │   └── replay.py         # JSONL reader + re-execution
│   └── cli/
│       └── main.py           # Click CLI: run / vault / replay / check
```

### Canonical Action schema

The loop and controller never know which model ran the session. Every provider adapter translates to this union:

```python
Action = click | double_click | mouse_move | drag
       | type_text | key_combo
       | scroll | wait
       | done | error
```

### Belief state

Each provider sees:
- `state.screenshot_b64` — current PNG, base64-encoded
- `state.history` — sliding window of last N `(screenshot, action)` pairs
- `state.summary` — rolling plain-text log of recent actions (~600 chars)

This mirrors robotics belief state: compressed world model, not raw sensor stream.

### Session JSONL format

```jsonl
{"type": "meta", "session_id": "...", "task": "...", "provider": "anthropic", ...}
{"type": "step", "step": 0, "action": {"type": "click", "x": 842, "y": 156}, "screenshot_b64": "..."}
{"type": "step", "step": 1, "action": {"type": "type_text", "text": "weather Tokyo"}, ...}
{"type": "meta", "session_id": "...", "ended_at": "...", "success": true, "total_steps": 2}
```

Intent is written before execution — if the process crashes mid-step, the log still captures what the agent intended.

---

## Adding a provider

Implement `BaseProvider` in two methods:

```python
class MyProvider(BaseProvider):
    @property
    def name(self) -> str:
        return "myprovider"

    def decide(self, state: State) -> Action:
        # call your model API, return a canonical Action
        ...

    def notify_result(self, state: State, action: Action, screenshot_after: str) -> None:
        # called after each action with post-action screenshot
        # no-op for stateless providers
        ...
```

Register it in `harness/providers/registry.py`:

```python
_REGISTRY["myprovider"] = "harness.providers.my_provider:MyProvider"
```

---

## Known limitations

- **Coordinate replay** — session replay uses recorded pixel coordinates. Layout changes between record and replay will mis-target actions.
- **Gemini requires grpcio** — `google-generativeai` depends on grpcio, which needs a pre-built wheel on some systems. Install with `pip install grpcio --only-binary :all:` if the source build fails.
- **macOS only tested** — mss and pynput are cross-platform but the permission check and key map are macOS-oriented.

---

## License

MIT
