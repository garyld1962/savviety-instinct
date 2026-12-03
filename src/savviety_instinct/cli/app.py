"""Instinct CLI (Typer).

Commands:
    instinct version   — print tool version and every registered metric version
    instinct --version — the same output as ``instinct version``
    instinct zombie    — score a tree for Zombie Code without storing anything
    instinct init      — scaffold .instinct/config.yaml and .gitignore entries
    instinct run       — print metrics for a tree and store them in .instinct/instinct.db
    instinct sync      — R2 reserved; prints "not available in this release"
    instinct curate    — R3 reserved
    instinct suggest   — R4 reserved
    instinct apply     — R4 reserved
    instinct serve     — R5 reserved (MCP)

MVP commands that are not yet implemented in this slice (`report`,
`explain`, `trend`, `vacuum`, `rebuild-db`) are intentionally NOT registered;
Typer's default unknown-command error is sufficient.

Typer prints a command's docstring as its ``--help`` text, so each
command docstring puts its design notes after a form feed, which
Click drops from help output. [inferred] Heavy layers are imported inside the
commands that need them, keeping ``--help`` and ``init`` fast.
Serves NFR-14 and FR-26.
"""

from __future__ import annotations

from pathlib import Path

import typer

from savviety_instinct import __version__
from savviety_instinct.config.loader import (
    ConfigFileError,
    scaffold_default_config,
)

app = typer.Typer(
    name="instinct",
    help="Instinct — measure what matters. Learn what your team does well. Apply it.",
    no_args_is_help=True,
    add_completion=False,
)


def _version_option(value: bool) -> None:
    """Print the same output as ``instinct version`` and exit when ``--version`` is set.

    Reuses :func:`version_cmd` rather than printing only the tool version, so
    the flag and the subcommand can never drift apart. The option is eager, so
    it runs before Typer resolves a subcommand and works on a bare
    ``instinct --version``. Serves PZA-FR-1.
    """
    if value:
        version_cmd()
        raise typer.Exit()


@app.callback()
def _callback(
    version: bool = typer.Option(
        False,
        "--version",
        callback=_version_option,
        is_eager=True,
        help="Print tool and metric versions and exit.",
    ),
) -> None:
    """Instinct — measure what matters. Learn what your team does well. Apply it."""


@app.command("version")
def version_cmd() -> None:
    """Print tool and metric versions.
    \f

    Lists every registered metric with its version, so a report can be
    matched to the formulas that produced it. Serves FR-8.
    """
    # Lazy import, as in run_cmd: analyze pulls in tree-sitter and the
    # metric modules, which the other commands do not need.
    from savviety_instinct.analyze import METRICS_REGISTRY

    typer.echo(f"instinct {__version__}")
    typer.echo("metrics:")
    for metric in sorted(METRICS_REGISTRY, key=lambda m: m.id):
        typer.echo(f"  {metric.id}: {metric.version}")


GITIGNORE_ENTRIES: tuple[str, ...] = (
    ".instinct/instinct.db",
    ".instinct/reports/",
)


def _read_or_empty(path: Path) -> str:
    """Return the text of `path`, or ``""`` when it does not exist yet.

    A missing ``.gitignore`` is the normal state of a fresh project, so it
    reads as empty rather than as an error.
    """
    return path.read_text() if path.exists() else ""


def _ensure_gitignore_entries(gitignore_path: Path, entries: tuple[str, ...]) -> None:
    """Append each entry to .gitignore if not already present. Creates file if missing."""
    existing = _read_or_empty(gitignore_path)
    existing_lines = {line.strip() for line in existing.splitlines()}
    missing = [e for e in entries if e not in existing_lines]
    if not missing:
        return
    # Ensure a trailing newline before appending.
    if existing and not existing.endswith("\n"):
        existing += "\n"
    appended = existing + "\n".join(missing) + "\n"
    gitignore_path.write_text(appended)


@app.command("init")
def init_cmd() -> None:
    """Scaffold .instinct/config.yaml and add runtime paths to .gitignore.
    \f

    [inferred] The database and reports are added to ``.gitignore`` because they
    are per-machine output. An existing config is an error, not an
    overwrite, so ``init`` never discards a declared ``scope``.
    Serves FR-24 and FR-26.
    """
    cwd = Path.cwd()
    config_path = cwd / ".instinct" / "config.yaml"
    try:
        scaffold_default_config(config_path)
    except ConfigFileError as e:
        typer.echo(f"Error: {e}")
        raise typer.Exit(code=1) from e
    _ensure_gitignore_entries(cwd / ".gitignore", GITIGNORE_ENTRIES)
    typer.echo(f"Scaffolded {config_path.relative_to(cwd)}")
    typer.echo("Updated .gitignore with Instinct runtime paths.")


@app.command("run")
def run_cmd(
    path: Path = typer.Argument(  # noqa: B008
        Path("."),
        help="File or directory to analyze (default: current directory). "
        "Must be a .py file or a dir with .py files.",
    ),
) -> None:
    """Analyze Python code at PATH and print metrics to stdout.

    Slice 5: persists observations to `.instinct/instinct.db` per D10
    while preserving the Slice 3 stdout output. Re-runs short-circuit
    via the dormant-artifact shortcut (arch §8.2). Full report layer
    arrives in Slice 6.
    \f

    Rows are sorted by file, line, name and metric before printing, so
    output is identical across runs on the same input. A config error
    exits 1 and a missing path exits 2. Serves FR-9, FR-12 and FR-25.
    """
    from savviety_instinct.analyze import run_pipeline_with_persistence
    from savviety_instinct.config.loader import ConfigFileError, load_config
    from savviety_instinct.storage.sqlite_store import SQLAlchemyObservationStore

    cwd = Path.cwd()
    config_path = cwd / ".instinct" / "config.yaml"
    try:
        config = load_config(config_path)
    except ConfigFileError as e:
        typer.echo(f"Config error: {e}", err=True)
        raise typer.Exit(code=1) from e

    if not path.exists():
        typer.echo(f"Path not found: {path}", err=True)
        raise typer.Exit(code=2)

    db_path = cwd / ".instinct" / "instinct.db"
    store = SQLAlchemyObservationStore(db_path)
    results, summary = run_pipeline_with_persistence(path, config, store, cwd=cwd)
    rows = list(results)

    # Deterministic sort.
    rows.sort(
        key=lambda r: (
            r[0].source_range.file_path,
            r[0].source_range.line_start,
            r[0].name,
            r[1].metric_id,
        )
    )

    for artifact, metric_value in rows:
        sr = artifact.source_range
        qualified = (
            artifact.name
            if artifact.enclosing_scope is None
            else f"{artifact.enclosing_scope}.{artifact.name}"
        )
        typer.echo(
            f"{sr.file_path}:{sr.line_start}-{sr.line_end}\t"
            f"{qualified}\t"
            f"{metric_value.metric_id}={metric_value.value}\t"
            f"{metric_value.confidence.value}"
        )

    typer.echo(
        f"[summary] {summary.files_parsed} files parsed, "
        f"{summary.files_skipped} files skipped, "
        f"{summary.functions_analyzed} functions analyzed",
        err=True,
    )


@app.command("zombie")
def zombie_cmd(
    path: Path = typer.Argument(  # noqa: B008
        Path("."), help="File or directory to scan (default: current directory)."
    ),
    fmt: str = typer.Option("rich", "--format", help="Output format: rich or json."),
    top: int = typer.Option(10, "--top", min=0, help="Number of hotspots to list."),
    lang: str = typer.Option(
        "python,typescript", "--lang", help="Comma list of languages: python, typescript."
    ),
    fail_above: int | None = typer.Option(
        None, "--fail-above", min=0, max=100, help="Exit 1 when the index is above this."
    ),
    include_tests: bool = typer.Option(
        False, "--include-tests", help="Also scan test, docs and example files."
    ),
) -> None:
    """Score PATH for Zombie Code and print the Zombie Index. Stores nothing.
    \f

    Registration only: the scan lives in ``cli/zombie.py``, imported here so
    ``--help`` stays fast. ``--format`` is checked here against the
    ``OutputFormat`` enum defined there, a bad value exiting 2. Serves PZA-FR-10 and PZA-FR-11.
    """
    from savviety_instinct.cli.zombie import OutputFormat, run_zombie

    try:
        output = OutputFormat(fmt)
    except ValueError as e:
        raise typer.BadParameter(f"choose rich or json, not {fmt!r}") from e
    run_zombie(path, output, top, lang, fail_above, include_tests)


_RESERVED_COMMAND_MESSAGE_FMT = (
    "Command '{cmd}' is not available in this release. "
    "See docs/04-architecture-spec.md §7 for the release roadmap."
)


def _reserved(cmd: str) -> None:
    typer.echo(_RESERVED_COMMAND_MESSAGE_FMT.format(cmd=cmd))
    raise typer.Exit(code=2)


@app.command("sync")
def sync_cmd() -> None:
    """Reserved (R2): push observations to the Postgres warehouse.
    \f

    Registered rather than left unknown so the user gets the release
    roadmap and exit code 2 instead of Typer's generic error
    (docs/decisions/ADR-002-mvp-boundary.md). Serves NFR-15.
    """
    _reserved("sync")


@app.command("curate")
def curate_cmd() -> None:
    """Reserved (R3): pattern curation.
    \f

    Registered rather than left unknown so the user gets the release
    roadmap and exit code 2 instead of Typer's generic error
    (docs/decisions/ADR-002-mvp-boundary.md). Serves NFR-15.
    """
    _reserved("curate")


@app.command("suggest")
def suggest_cmd() -> None:
    """Reserved (R4): suggestion generation.
    \f

    Registered rather than left unknown so the user gets the release
    roadmap and exit code 2 instead of Typer's generic error
    (docs/decisions/ADR-002-mvp-boundary.md). Serves NFR-15.
    """
    _reserved("suggest")


@app.command("apply")
def apply_cmd() -> None:
    """Reserved (R4): apply suggested changes.
    \f

    Registered rather than left unknown so the user gets the release
    roadmap and exit code 2 instead of Typer's generic error
    (docs/decisions/ADR-002-mvp-boundary.md). Serves NFR-15.
    """
    _reserved("apply")


@app.command("serve")
def serve_cmd() -> None:
    """Reserved (R5): MCP server.
    \f

    Registered rather than left unknown so the user gets the release
    roadmap and exit code 2 instead of Typer's generic error
    (docs/decisions/ADR-002-mvp-boundary.md). Serves NFR-15.
    """
    _reserved("serve")
