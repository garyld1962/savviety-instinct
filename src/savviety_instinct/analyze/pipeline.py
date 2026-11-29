"""Analysis pipeline — walk a path, parse each source file, compute metrics.

Arch §5.3. Slice 3: single-threaded, synchronous, no storage writes. Yields
`(Artifact, MetricValue)` tuples for CLI consumers. Parse errors are soft —
file skipped, logged to stderr, counted in summary. Non-parse errors
propagate. Each file is routed to its adapter by extension through
the registry. Serves FR-5, FR-7, NFR-10 and PZA-FR-3.
"""

from __future__ import annotations

import fnmatch
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from savviety_instinct.config.models import InstinctConfig
from savviety_instinct.core.types import (
    AnalysisContext,
    Artifact,
    ArtifactKind,
    MetricValue,
    SourceRange,
)
from savviety_instinct.parse.adapter import get_adapter, registered_extensions
from savviety_instinct.parse.hashing import hash_ast_sexp
from savviety_instinct.parse.types import FunctionDefNode, ParseResult


@dataclass
class PipelineSummary:
    """Mutable summary. Callers drain the iterator before reading.

    [inferred] Mutable because it is filled while the generator runs;
    returning it alongside the iterator lets the CLI stream results and
    still print totals at the end. Serves FR-5.
    """

    files_parsed: int = 0
    files_skipped: int = 0
    functions_analyzed: int = 0


def run_pipeline(
    path: Path, config: InstinctConfig
) -> tuple[Iterator[tuple[Artifact, MetricValue]], PipelineSummary]:
    """Return (generator of (Artifact, MetricValue), summary).

    The summary is a mutable dataclass updated as the generator yields. Callers
    should drain the iterator before reading summary fields. A missing
    `path` raises before the generator is created, so the CLI can report
    it without starting a run. Serves FR-7 and FR-9.
    """
    if not path.exists():
        raise FileNotFoundError(f"Path not found: {path}")

    summary = PipelineSummary()
    files = _discover_files(path, config.suppress)
    return _iter_metrics(files, summary), summary


def _iter_metrics(
    files: list[Path], summary: PipelineSummary
) -> Iterator[tuple[Artifact, MetricValue]]:
    """Parse each of `files` and yield every applicable metric, updating `summary`.

    A generator at module level rather than a closure inside
    :func:`run_pipeline`, so the validation that must run eagerly and the
    work that must run lazily are separate functions. A file that fails to
    parse is counted as skipped and reported on stderr. Serves FR-7 and FR-9.
    """
    # Lazy import: analyze/__init__.py imports this module at load, so a
    # module-level import would form analyze → pipeline → analyze.
    # NOTE: kept inside the generator (not at module top) so tests that
    # monkeypatch analyze.METRICS_REGISTRY see the patched value — do not
    # "clean up" to a top-level import without providing another test seam.
    from savviety_instinct.analyze import METRICS_REGISTRY

    for source_path in files:
        result = get_adapter(source_path.suffix).parse_path(source_path)
        if not result.ok:
            summary.files_skipped += 1
            _report_parse_error(source_path, result)
            continue
        summary.files_parsed += 1
        ctx = AnalysisContext(parse_result=result)
        summary.functions_analyzed += len(result.functions)

        # Dispatch: module first for deterministic ordering, then functions.
        # Apply applies_to filter so each metric only fires on its intended kinds.
        for artifact in build_artifacts(source_path, result):
            for metric in METRICS_REGISTRY:
                if artifact.kind in metric.applies_to:
                    yield artifact, metric.compute(artifact, ctx)


def _report_parse_error(source_path: Path, result: ParseResult) -> None:
    """Print the first parse error of `result` on stderr, or ``unknown`` when there is none.

    Stderr keeps the note out of report output that a caller may pipe.
    """
    err = result.errors[0] if result.errors else None
    print(
        f"[parse-error] {source_path}: {err.message if err else 'unknown'}",
        file=sys.stderr,
    )


def _discover_files(path: Path, suppress: list[str]) -> list[Path]:
    """Enumerate files with a registered extension under path, honoring suppressions.

    Filters on :func:`registered_extensions` rather than a hard-coded glob,
    so a newly registered adapter's files are picked up without touching
    discovery. Returns a sorted list for deterministic iteration. `path` may
    be a file (returned as-is unless suppressed or unregistered) or a
    directory. TypeScript declaration files (names ending ``.d.ts``) are
    skipped because they hold types only, no executable code to measure;
    the ``.ts`` suffix alone would otherwise admit them. Serves PZA-FR-3
    and PZA-FR-6.
    """
    extensions = registered_extensions()
    if path.is_file():
        if _is_suppressed(path, suppress):
            return []
        return [path] if _is_source_file(path, extensions) else []
    candidates = sorted(p for p in path.rglob("*") if _is_source_file(p, extensions))
    return [p for p in candidates if not _is_suppressed(p, suppress)]


def _is_source_file(path: Path, extensions: frozenset[str]) -> bool:
    """True when `path` has a registered extension and is not a ``.d.ts`` file."""
    return path.suffix in extensions and not path.name.endswith(".d.ts")


def _is_suppressed(path: Path, patterns: list[str]) -> bool:
    # fnmatch treats a leading "**/" as "at least one directory, then /".
    # A relative top-level path such as ".venv/lib/x.py" has no directory
    # before ".venv", so "**/.venv/**" never matched it and `instinct run .`
    # walked the virtualenv. Also try the pattern with "**/" stripped so it
    # matches from the root.
    s = path.as_posix()
    for pat in patterns:
        if fnmatch.fnmatch(s, pat):
            return True
        if pat.startswith("**/") and fnmatch.fnmatch(s, pat[3:]):
            return True
    return False


def _module_ast_hash(functions: tuple[FunctionDefNode, ...]) -> str:
    """Shape-invariant hash for a module artifact.

    Defined as hash_ast_sexp(joined function ast_hashes). Changes when a
    function is added, removed, or structurally modified; invariant across
    identifier/literal renames (per-function ast_hash is already invariant).

    Modules with zero functions get a stable hash of the empty joined string;
    consistent across empty modules. Uses hash_ast_sexp so the backend
    (blake3 / xxhash) is consistent with per-function ast_hash from Slice 2.
    """
    joined = "|".join(fn.ast_hash for fn in functions)
    return hash_ast_sexp(joined)


def build_artifacts(source_path: Path, result: ParseResult) -> list[Artifact]:
    """Build the MODULE artifact for a parsed file, then one FUNCTION artifact each.

    Shared by :func:`run_pipeline` and the persistence wrapper so both emit
    identical artifacts; the two copies had already drifted in docstring
    and could drift in behaviour. The module comes first so metric dispatch
    order is deterministic. Language comes from `result.language`, not a
    constant, so the same code serves every registered adapter. CLASS
    artifacts are not emitted. Serves PZA-FR-3.
    """
    module_artifact = Artifact(
        ast_hash=_module_ast_hash(result.functions),
        language=result.language,
        kind=ArtifactKind.MODULE,
        name=str(source_path),
        enclosing_scope=None,
        source_range=SourceRange(
            file_path=str(source_path),
            line_start=1,
            line_end=max(result.line_count, 1),
        ),
    )
    function_artifacts = [
        Artifact(
            ast_hash=fn.ast_hash,
            language=result.language,
            kind=ArtifactKind.FUNCTION,
            name=fn.name,
            enclosing_scope=fn.enclosing_class,
            source_range=fn.source_range,
        )
        for fn in result.functions
    ]
    return [module_artifact, *function_artifacts]
