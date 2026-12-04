"""``instinct zombie``: an Ephemeral Scan that prints a Zombie Index and stores nothing.

The scan reads source files, parses them through the extension-keyed
registry, computes metrics in memory and hands both to
:func:`savviety_instinct.report.zombie.compute`. It needs no
``.instinct/`` directory, config file or git checkout, and it writes no
file, so it is safe to run on any tree, including a read-only one. The
``instinct run`` suppress list is deliberately not used: a fixed skip list
(:data:`~savviety_instinct.analyze.pipeline.SKIP_DIRS`, the same one
``instinct run`` applies to non-Python files) keeps the scan free of
configuration. Files are parsed
from bytes read here, under their scan-root-relative path, so every path
in the report is relative with forward slashes and no absolute path can
leak into output that is compared across machines. Serves PZA-FR-10,
PZA-FR-11 and PZA-FR-13.
"""

from __future__ import annotations

import json
import os
import sys
from enum import StrEnum
from pathlib import Path, PurePosixPath
from typing import Any, Final

import typer
from rich.console import Console
from rich.markup import escape
from rich.table import Table

from savviety_instinct.analyze import METRICS_REGISTRY
from savviety_instinct.analyze.pipeline import SKIP_DIRS, build_artifacts
from savviety_instinct.core.types import AnalysisContext, Language
from savviety_instinct.parse.adapter import get_adapter
from savviety_instinct.report.zombie import ZombieReport, compute

#: The line the rich output prints to label the Zombie Index as a heuristic.
_HEURISTIC_NOTE: Final = "Heuristic: the Zombie Index is a ranking aid, not a verdict."

_LANGUAGES: Final = {"python": Language.PYTHON, "typescript": Language.TYPESCRIPT}
"""``--lang`` names mapped to the languages they select."""

_LANGUAGE_OF_EXTENSION: Final = {
    ".py": Language.PYTHON,
    ".ts": Language.TYPESCRIPT,
    ".mts": Language.TYPESCRIPT,
    ".cts": Language.TYPESCRIPT,
    ".tsx": Language.TYPESCRIPT,
}
"""Extensions the scan picks up, and the language each belongs to."""

NON_PRODUCT_DIRS: Final = frozenset({"tests", "test", "__tests__", "docs", "examples"})
"""Directory names whose files are tests, documentation or samples, not the product.

Skipped by default because they bend every share the index is built
from. On requests, click and httpx, test code held about 60% of the
Functions and almost no swallowed handlers or black holes, which diluted
those two sub-scores, while its look-alike test functions and undocumented
test classes raised clone sprawl and undocumented complexity (50 of 62
clones on httpx, 21 of 24 undocumented classes on requests). Serves
PZA-FR-10. [inferred] Owner decision 2026-12-03.
"""

_TEST_STEM_SUFFIXES: Final = (".test", ".spec")
"""Endings of a test file's stem by TypeScript convention, as in ``a.test.ts``."""


def _is_test_file(name: str) -> bool:
    """True for ``test_*.py``, ``*_test.py``, ``conftest.py`` and ``*.test.*`` / ``*.spec.*`` files."""
    path = PurePosixPath(name)
    if path.suffix == ".py":
        return path.stem.startswith("test_") or path.stem.endswith("_test") or name == "conftest.py"
    return path.stem.endswith(_TEST_STEM_SUFFIXES)


class OutputFormat(StrEnum):
    """Output formats for ``instinct zombie``; a closed enum so Typer rejects others with exit 2. Serves PZA-FR-10."""

    #: A formatted report for a terminal.
    RICH = "rich"
    #: One JSON document on stdout.
    JSON = "json"


def parse_languages(value: str) -> frozenset[Language]:
    """Parse a ``--lang`` comma list into languages.

    An unknown name is a usage error (exit 2) rather than silently ignored,
    so a typo cannot produce an empty scan that looks healthy.
    Serves PZA-FR-10.
    """
    selected: set[Language] = set()
    for name in (part.strip() for part in value.split(",")):
        if name not in _LANGUAGES:
            raise typer.BadParameter(
                f"unknown language {name!r}; choose from {', '.join(sorted(_LANGUAGES))}"
            )
        selected.add(_LANGUAGES[name])
    return frozenset(selected)


def discover(
    root: Path, languages: frozenset[Language], *, include_tests: bool = False
) -> list[tuple[Path, str]]:
    """Return ``(path, relative posix path)`` for each file to scan, in sorted order.

    Skip-list directories are pruned during the walk instead of filtered
    afterwards, so ``node_modules`` is never traversed. ``.d.ts`` files
    hold types only and are skipped. Unless `include_tests` is set, test
    files and :data:`NON_PRODUCT_DIRS` directories are skipped too. Both
    skips apply below ``root`` only: a file given as ``root`` is scanned on
    its own, named by its basename, and a ``root`` that is itself a test
    directory is scanned, because naming it is asking for it. Serves
    PZA-FR-10.
    """
    found: list[tuple[Path, str]] = []
    skipped_dirs = SKIP_DIRS if include_tests else SKIP_DIRS | NON_PRODUCT_DIRS

    def wanted(name: str) -> bool:
        """Return whether `name` is in a selected language and is not a ``.d.ts`` file."""
        lang = _LANGUAGE_OF_EXTENSION.get(PurePosixPath(name).suffix)
        return lang in languages and not name.endswith(".d.ts")

    if root.is_file():
        return [(root, root.name)] if wanted(root.name) else []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in skipped_dirs)
        for name in sorted(filenames):
            if wanted(name) and (include_tests or not _is_test_file(name)):
                full = Path(dirpath) / name
                found.append((full, full.relative_to(root).as_posix()))
    found.sort(key=lambda pair: pair[1])
    return found


def scan(
    root: Path,
    scan_root: str,
    languages: frozenset[Language],
    top: int,
    *,
    include_tests: bool = False,
) -> ZombieReport:
    """Parse and measure every discovered file, then score the lot.

    A file that cannot be read is skipped and noted on stderr, not fatal. A
    file with syntax errors is still measured on what parsed and counted in
    ``files_with_errors``.

    Every file that parses is measured: no error from a metric is caught
    here. An earlier version caught ``RecursionError`` per file and kept
    the file's Functions without their metric rows, which scored the most
    deeply nested code as clean and let it pass ``--fail-above``. The
    metric walks no longer recurse, so that error does not arise from
    nesting depth, and a Function is never scored without its metrics.
    Serves PZA-FR-10 and PZA-FR-11.
    """
    results = []
    metrics = []
    unreadable = 0
    for path, rel in discover(root, languages, include_tests=include_tests):
        try:
            source = path.read_bytes()
        except OSError:
            unreadable += 1
            continue
        result = get_adapter(path.suffix).parse_source(source, rel)
        ctx = AnalysisContext(parse_result=result)
        results.append(result)
        metrics.extend(
            [
                (artifact, metric.compute(artifact, ctx))
                for artifact in build_artifacts(Path(rel), result)
                for metric in METRICS_REGISTRY
                if artifact.kind in metric.applies_to
            ]
        )
    if unreadable:
        print(f"[skipped] {unreadable} unreadable file(s)", file=sys.stderr)
    return compute(results, metrics, top=top, scan_root=scan_root, languages=languages)


def to_json(report: ZombieReport) -> str:
    """Serialize a report with the fixed key order of the public interface.

    No timestamp is included, and every path is already relative, so two
    scans of one tree give byte-identical output. Serves PZA-FR-11.
    """
    payload: dict[str, Any] = {
        "tool_version": report.tool_version,
        "scan_root": report.scan_root,
        "languages": [lang.value for lang in report.languages],
        "heuristic": True,
        "zombie_index": report.zombie_index,
        "band": report.band.value if report.band else None,
        "sub_scores": [
            {
                "name": s.name,
                "weight": s.weight,
                "eligible": s.eligible,
                "tripped": s.tripped,
                "score": s.score,
            }
            for s in report.sub_scores
        ],
        "files_scanned": report.files_scanned,
        "files_with_errors": report.files_with_errors,
        "functions_scored": report.functions_scored,
        "hotspots": [
            {
                "file_path": h.file_path,
                "line": h.line,
                "qualname": h.qualname,
                "language": h.language.value,
                "kind": h.kind.value,
                "signals": list(h.signals),
                "hint": h.hint,
                "inner": [
                    {
                        "line_start": r.line_start,
                        "line_end": r.line_end,
                        "kind": r.kind,
                        "cognitive": r.cognitive,
                        "share_percent": r.share_percent,
                    }
                    for r in h.inner
                ],
            }
            for h in report.hotspots
        ],
    }
    return json.dumps(payload, indent=2)


def render_rich(report: ZombieReport) -> None:
    """Print the report for a person: index, band, sub-scores, counts and hotspots.

    Every cell that comes from the report is escaped before Rich sees it.
    Rich reads ``[word]`` as a style tag and drops it, which would turn the
    route ``app/[id]/page.tsx`` into ``app//page.tsx`` and print a
    ``[getter]``/``[setter]`` accessor pair as two identical rows. All cells
    are escaped, not only paths and symbols, so a later change to signal
    names or hints cannot reintroduce the loss. Serves PZA-FR-11.
    """
    console = Console()
    if report.zombie_index is None:
        console.print("No functions found to score.")
        console.print(_HEURISTIC_NOTE)
        return
    console.print(f"Zombie Index: {report.zombie_index} ({report.band})")
    table = Table("Sub-score", "Weight", "Tripped", "Eligible", "Score")
    for s in report.sub_scores:
        table.add_row(
            escape(s.name), str(s.weight), str(s.tripped), str(s.eligible), f"{s.score:.3f}"
        )
    console.print(table)
    console.print(
        f"{report.files_scanned} files scanned, {report.files_with_errors} with errors, "
        f"{report.functions_scored} functions scored"
    )
    if report.hotspots:
        spots = Table("Location", "Symbol", "Signals", "Hint")
        for h in report.hotspots:
            spots.add_row(
                escape(f"{h.file_path}:{h.line}"),
                escape(h.qualname),
                escape(", ".join(h.signals)),
                escape(h.hint),
            )
            for r in h.inner:
                spots.add_row(
                    escape(f"  lines {r.line_start}-{r.line_end}"),
                    escape(r.kind),
                    escape(
                        ""
                        if r.cognitive is None
                        else f"cognitive {r.cognitive} ({r.share_percent}%)"
                    ),
                    "",
                )
        console.print(spots)
    console.print(_HEURISTIC_NOTE)


def run_zombie(
    path: Path,
    fmt: OutputFormat,
    top: int,
    lang: str,
    fail_above: int | None,
    include_tests: bool = False,
) -> None:
    """Run the scan, print it and exit 1 when the gate fails.

    The gate fails when the index exceeds ``fail_above``, or when there is
    no index at all and a threshold was given: an empty scan cannot show
    the tree is healthy. A missing path is a usage error (exit 2).
    Serves PZA-FR-10 and PZA-FR-13.
    """
    languages = parse_languages(lang)
    if not path.exists():
        typer.echo(f"Path not found: {path}", err=True)
        raise typer.Exit(code=2)
    report = scan(
        path,
        str(path) if str(path) != "" else ".",
        languages,
        top,
        include_tests=include_tests,
    )
    if fmt is OutputFormat.JSON:
        typer.echo(to_json(report))
    else:
        render_rich(report)
    if fail_above is not None and (report.zombie_index is None or report.zombie_index > fail_above):
        raise typer.Exit(code=1)
