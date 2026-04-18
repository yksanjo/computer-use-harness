from harness.core.types import Action
from rich.console import Console

console = Console()


class DryRunController:
    def execute(self, action: Action) -> None:
        console.print(f"  [yellow][dry-run][/yellow] {action.model_dump_json()}")

    def stop(self) -> None:
        pass
