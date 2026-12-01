"""Tests for analyze.pipeline — file walking + metric dispatch."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest

from savviety_instinct.analyze.pipeline import (
    _discover_files,
    _is_suppressed,
    build_artifacts,
    run_pipeline,
)
from savviety_instinct.config.models import InstinctConfig
from savviety_instinct.core.types import ArtifactKind, Language
from savviety_instinct.parse.adapter import get_adapter
from tests._helpers import expected_row_count

FIXTURES = Path(__file__).parent / "fixtures" / "python"


def _cfg(**overrides) -> InstinctConfig:
    base: dict = dict(scope="personal", suppress=[])
    base.update(overrides)
    return InstinctConfig(**base)


def test_run_single_file_yields_expected_metrics() -> None:
    results, summary = run_pipeline(FIXTURES / "metric_fixtures.py", _cfg())
    results = list(results)
    # 10 functions × 6 metrics + 1 module × 1 metric = 61 rows (Slice 4b added trivial_delegation_ratio).
    assert len(results) == expected_row_count(n_functions=10, n_modules=1)
    assert summary.files_parsed == 1
    assert summary.files_skipped == 0
    assert summary.functions_analyzed == 10


def test_run_directory_walks_recursively() -> None:
    results, summary = run_pipeline(FIXTURES, _cfg())
    results = list(results)
    # FIXTURES contains multiple .py files. At least 61 rows from metric_fixtures.py.
    assert len(results) >= expected_row_count(n_functions=10, n_modules=1)
    assert summary.files_parsed >= 1


def test_suppression_skips_files() -> None:
    results, summary = run_pipeline(FIXTURES, _cfg(suppress=["**/metric_fixtures.py"]))
    files_seen = {r[0].source_range.file_path for r in results}
    assert not any("metric_fixtures.py" in f for f in files_seen)


def test_syntax_error_file_is_skipped_with_stderr_log(capsys) -> None:
    results, summary = run_pipeline(FIXTURES / "syntax_error.py", _cfg())
    list(results)  # drain
    captured = capsys.readouterr()
    assert "[parse-error]" in captured.err
    assert summary.files_skipped == 1
    assert summary.files_parsed == 0


def test_nonexistent_path_raises() -> None:
    with pytest.raises(FileNotFoundError):
        list(run_pipeline(Path("/nonexistent/path"), _cfg())[0])


def test_returns_deterministic_order() -> None:
    gen1, _ = run_pipeline(FIXTURES / "metric_fixtures.py", _cfg())
    gen2, _ = run_pipeline(FIXTURES / "metric_fixtures.py", _cfg())
    order1 = [(r[0].name, r[1].metric_id) for r in gen1]
    order2 = [(r[0].name, r[1].metric_id) for r in gen2]
    assert order1 == order2


def test_pipeline_summary_is_mutable_view() -> None:
    """Summary reflects counts after the iterator is drained."""
    results, summary = run_pipeline(FIXTURES / "metric_fixtures.py", _cfg())
    assert summary.files_parsed == 0  # pre-drain
    list(results)  # drain
    assert summary.files_parsed == 1  # post-drain


@pytest.mark.parametrize(
    ("path", "pattern", "expected"),
    [
        # Relative, top-level: these are what `instinct run .` produces.
        (Path(".venv/lib/site.py"), "**/.venv/**", True),
        (Path("test_foo.py"), "**/test_*.py", True),
        (Path("tests/test_foo.py"), "**/tests/**", True),
        # Nested and absolute forms already matched before the fix and must still match.
        (Path("pkg/.venv/x.py"), "**/.venv/**", True),
        (Path("/abs/.venv/x.py"), "**/.venv/**", True),
        # Ordinary source must not be suppressed.
        (Path("src/pkg/mod.py"), "**/.venv/**", False),
        (Path("src/pkg/mod.py"), "**/test_*.py", False),
    ],
)
def test_is_suppressed_matches_leading_doublestar_at_root(
    path: Path, pattern: str, expected: bool
) -> None:
    """fnmatch('**/.venv/**') needs a directory before '.venv'; a relative
    top-level path has none, so the default suppress list was inert for
    `instinct run .` (2026-09-03 review, blocker 3)."""
    assert _is_suppressed(path, [pattern]) is expected


def test_discover_files_skips_typescript_vendor_generated_and_test_files(
    tmp_path: Path,
) -> None:
    """With no suppress patterns at all, TypeScript dependencies, build
    output and tests are still left out (review finding F-3)."""
    kept = ["src/app.ts", "src/view.tsx"]
    skipped = [
        "node_modules/pkg/index.ts",
        ".next/server/page.ts",
        "dist/app.ts",
        "build/app.ts",
        ".venv/lib/x.ts",
        "src/__tests__/app.ts",
        "src/app.test.ts",
        "src/view.spec.tsx",
    ]
    for name in kept + skipped:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("")
    assert _discover_files(tmp_path, []) == [tmp_path / name for name in kept]
    assert _discover_files(tmp_path / "src" / "app.test.ts", []) == []


def test_discover_files_default_skips_leave_python_files_alone(tmp_path: Path) -> None:
    """The built-in skips must not change which Python files `instinct run` sees."""
    names = ["build/gen.py", "node_modules/gyp/gyp.py", "pkg/mod.spec.py", "pkg/mod.py"]
    for name in names:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("")
    assert _discover_files(tmp_path, []) == sorted(tmp_path / name for name in names)


def test_discover_files_scans_a_root_named_like_a_skip_directory(tmp_path: Path) -> None:
    """A root directory called ``build`` is still scanned for its files."""
    root = tmp_path / "build"
    root.mkdir()
    (root / "app.ts").write_text("")
    assert _discover_files(root, []) == [root / "app.ts"]


def test_discover_files_selects_only_registered_extensions(tmp_path: Path) -> None:
    """Discovery returns ``.py`` files and leaves out ``.rs`` and ``.txt``, as a root too."""
    (tmp_path / "a.py").write_text("x = 1\n")
    (tmp_path / "b.rs").write_text("fn main() {}\n")
    (tmp_path / "notes.txt").write_text("hi\n")
    assert _discover_files(tmp_path, []) == [tmp_path / "a.py"]
    assert _discover_files(tmp_path / "b.rs", []) == []


def test_build_artifacts_takes_language_from_parse_result() -> None:
    """Guard that artifacts carry the ParseResult's language, not a constant.

    The Python fixture is relabelled as TypeScript so that a ``build_artifacts``
    which hard-codes ``Language.PYTHON`` fails here; asserting on an unmodified
    Python result could not tell the two implementations apart.
    """
    path = FIXTURES / "metric_fixtures.py"
    result = dataclasses.replace(
        get_adapter(path.suffix).parse_path(path), language=Language.TYPESCRIPT
    )
    artifacts = build_artifacts(path, result)
    assert artifacts[0].kind is ArtifactKind.MODULE
    assert all(a.kind is ArtifactKind.FUNCTION for a in artifacts[1:])
    assert len(artifacts) == 1 + len(result.functions)
    assert {a.language for a in artifacts} == {Language.TYPESCRIPT}
