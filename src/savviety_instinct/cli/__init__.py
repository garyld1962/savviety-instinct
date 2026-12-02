"""CLI entry point (Typer).

Re-exports only ``app`` so the console-script target in
``pyproject.toml`` stays stable while commands move inside
``cli/app.py``. The CLI is thin: it parses arguments and dispatches
to the layers below it (arch §2). Serves NFR-14.
"""

from savviety_instinct.cli.app import app

__all__ = ["app"]
