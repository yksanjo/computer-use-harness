from __future__ import annotations
from pathlib import Path

import click
from rich.console import Console

console = Console()


@click.group()
@click.version_option("0.1.0")
def main() -> None:
    """Computer use agent harness — model-agnostic sense-plan-act loop."""


# ── harness run ──────────────────────────────────────────────────────────────

@main.command()
@click.argument("task")
@click.option("--provider", "-p", default="anthropic",
              type=click.Choice(["anthropic", "openai", "gemini"]),
              help="Vision model provider.")
@click.option("--model", "-m", default=None,
              help="Model name override. Defaults to provider's recommended model.")
@click.option("--max-steps", default=50, show_default=True)
@click.option("--sessions-dir", default="./sessions", type=click.Path(),
              help="Directory to write session JSONL files.")
@click.option("--dry-run", is_flag=True,
              help="Plan but do not execute actions.")
@click.option("--width", default=1366, show_default=True, help="Display width px.")
@click.option("--height", default=768, show_default=True, help="Display height px.")
@click.option("--step-delay", default=500, show_default=True,
              help="Milliseconds between steps.")
def run(
    task: str,
    provider: str,
    model: str | None,
    max_steps: int,
    sessions_dir: str,
    dry_run: bool,
    width: int,
    height: int,
    step_delay: int,
) -> None:
    """Run the agent on TASK."""
    import uuid
    from harness.capture.mss_capturer import MssScreenCapturer
    from harness.core.loop import SensePlanActLoop
    from harness.input.dry_run_controller import DryRunController
    from harness.input.pynput_controller import PynputController
    from harness.providers.base import ProviderConfig
    from harness.providers.registry import default_model, get_provider
    from harness.session.logger import JsonlSessionLogger
    from harness.vault.vault import CredentialVault

    vault = CredentialVault()
    try:
        api_key = vault.get(f"{provider}_api_key")
    except KeyError:
        raise click.ClickException(
            f"No API key for {provider!r}. "
            f"Run: harness vault set {provider}_api_key"
        )

    config = ProviderConfig(
        api_key=api_key,
        model=model or default_model(provider),
        display_width=width,
        display_height=height,
    )

    session_id = str(uuid.uuid4())
    logger = JsonlSessionLogger(Path(sessions_dir), session_id)

    loop = SensePlanActLoop(
        provider=get_provider(provider, config),
        capturer=MssScreenCapturer(),
        controller=DryRunController() if dry_run else PynputController(),
        logger=logger,
        max_steps=max_steps,
        step_delay_ms=step_delay,
    )

    meta = loop.run(task)
    console.print(f"\n[dim]Session:[/dim] {logger.path}")
    console.print(f"[dim]Steps: {meta.total_steps}  Success: {meta.success}[/dim]")


# ── harness vault ────────────────────────────────────────────────────────────

@main.group()
def vault() -> None:
    """Manage encrypted credentials."""


@vault.command("set")
@click.argument("key")
@click.argument("value", required=False)
@click.option("--from-env", metavar="ENV_VAR",
              help="Read value from this environment variable.")
def vault_set(key: str, value: str | None, from_env: str | None) -> None:
    """Store a credential. Value can be passed as arg, env var, or prompted."""
    import os
    from harness.vault.vault import CredentialVault

    if from_env:
        value = os.environ.get(from_env)
        if not value:
            raise click.ClickException(f"Env var {from_env!r} is not set.")
    if not value:
        value = click.prompt(f"Value for {key!r}", hide_input=True)

    CredentialVault().set(key, value)
    console.print(f"[green]Stored[/green] {key!r}")


@vault.command("get")
@click.argument("key")
def vault_get(key: str) -> None:
    """Print a stored credential to stdout."""
    from harness.vault.vault import CredentialVault
    click.echo(CredentialVault().get(key))


@vault.command("list")
def vault_list() -> None:
    """List all stored credential keys."""
    from harness.vault.vault import CredentialVault
    for k in CredentialVault().list_keys():
        console.print(f"  {k}")


@vault.command("delete")
@click.argument("key")
def vault_delete(key: str) -> None:
    """Delete a credential from the vault."""
    from harness.vault.vault import CredentialVault
    CredentialVault().delete(key)
    console.print(f"[yellow]Deleted[/yellow] {key!r}")


# ── harness replay ───────────────────────────────────────────────────────────

@main.command()
@click.argument("session_file", type=click.Path(exists=True))
@click.option("--speed", default=1.0, show_default=True, help="Playback speed multiplier.")
@click.option("--start-step", default=0, show_default=True)
@click.option("--dry-run", is_flag=True, help="Print actions without executing.")
def replay(session_file: str, speed: float, start_step: int, dry_run: bool) -> None:
    """Replay a recorded session from SESSION_FILE."""
    from harness.session.replay import SessionReplayer
    SessionReplayer(Path(session_file), dry_run=dry_run).replay(
        speed=speed, start_step=start_step
    )


# ── harness check ────────────────────────────────────────────────────────────

@main.command()
def check() -> None:
    """Verify screen capture and input permissions."""
    console.print("[bold]Checking permissions...[/bold]")

    try:
        from harness.capture.mss_capturer import MssScreenCapturer
        c = MssScreenCapturer()
        b64 = c.capture_b64()
        c.close()
        console.print(f"[green]✓[/green] Screen capture OK ({len(b64)} chars)")
    except Exception as exc:
        console.print(f"[red]✗[/red] Screen capture failed: {exc}")
        console.print("  → Grant Screen Recording in System Settings > Privacy")

    try:
        from pynput import mouse
        m = mouse.Controller()
        pos = m.position
        console.print(f"[green]✓[/green] Input control OK (cursor at {pos})")
    except Exception as exc:
        console.print(f"[red]✗[/red] Input control failed: {exc}")
        console.print("  → Grant Accessibility in System Settings > Privacy")
