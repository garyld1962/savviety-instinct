"""CLI tests for ``instinct zombie``: output shape, discovery, exit codes and purity.

Each test builds its own tree under ``tmp_path`` and shares no state.
Serves PZA-FR-10, PZA-FR-11 and PZA-FR-13.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from pytest import MonkeyPatch
from typer.testing import CliRunner

from savviety_instinct.cli.app import app

runner = CliRunner()

PY_SOURCE = """
def swallow(items):
    total = 0
    for item in items:
        try:
            total += int(item)
        except ValueError:
            pass
    return total
"""

TS_SOURCE = """
export function pick(a: number, b: number): number {
  if (a > b) {
    return a;
  }
  return b;
}
"""

KEYS = [
    "tool_version",
    "scan_root",
    "languages",
    "heuristic",
    "zombie_index",
    "band",
    "sub_scores",
    "files_scanned",
    "files_with_errors",
    "functions_scored",
    "hotspots",
]


def _tree(root: Path) -> Path:
    (root / "pkg" / "sub").mkdir(parents=True)
    (root / "pkg" / "a.py").write_text(PY_SOURCE)
    (root / "pkg" / "sub" / "b.ts").write_text(TS_SOURCE)
    return root


def _json(*args: str) -> dict:
    result = runner.invoke(app, ["zombie", *args, "--format", "json"])
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout)


def _snapshot(root: Path) -> dict[str, tuple[int, str]]:
    return {
        p.relative_to(root).as_posix(): (
            p.stat().st_size,
            hashlib.sha256(p.read_bytes()).hexdigest(),
        )
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def test_json_key_set_and_order(tmp_path: Path) -> None:
    data = _json(str(_tree(tmp_path)))
    assert list(data) == KEYS
    assert data["heuristic"] is True
    assert len(data["sub_scores"]) == 5
    assert data["scan_root"] == str(tmp_path)


def test_paths_are_relative_with_forward_slashes(tmp_path: Path) -> None:
    data = _json(str(_tree(tmp_path)))
    paths = {h["file_path"] for h in data["hotspots"]}
    assert paths
    assert all(not p.startswith("/") and "\\" not in p for p in paths)
    assert "pkg/a.py" in paths


def test_top_limits_hotspots(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    assert len(_json(str(root))["hotspots"]) >= 1
    assert _json(str(root), "--top", "0")["hotspots"] == []


def test_lang_filters(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    py = _json(str(root), "--lang", "python")
    ts = _json(str(root), "--lang", "typescript")
    assert py["languages"] == ["python"] and py["files_scanned"] == 1
    assert ts["languages"] == ["typescript"] and ts["files_scanned"] == 1
    assert _json(str(root))["files_scanned"] == 2


def test_unknown_lang_is_usage_error(tmp_path: Path) -> None:
    result = runner.invoke(app, ["zombie", str(_tree(tmp_path)), "--lang", "ruby"])
    assert result.exit_code == 2


def test_unknown_format_is_usage_error(tmp_path: Path) -> None:
    result = runner.invoke(app, ["zombie", str(_tree(tmp_path)), "--format", "xml"])
    assert result.exit_code == 2


def test_skip_list_and_declaration_files_are_not_scanned(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    for skipped in ("node_modules", ".next", "dist", "build", ".venv"):
        (root / skipped).mkdir()
        (root / skipped / "x.py").write_text(PY_SOURCE)
    (root / "types.d.ts").write_text("export declare function f(): void;\n")
    assert _json(str(root))["files_scanned"] == 2


def test_module_and_tsx_extensions_are_scanned(tmp_path: Path) -> None:
    """``.mts``, ``.cts`` and ``.tsx`` files are discovered as TypeScript.

    The command keeps its own extension map, separate from the adapter
    registry, so the registry tests do not protect it: dropping an entry
    there would silently shrink the scan. Serves PZA-FR-10.
    """
    for name in ("a.mts", "b.cts", "c.tsx"):
        (tmp_path / name).write_text(TS_SOURCE)
    data = _json(str(tmp_path))
    assert data["files_scanned"] == 3
    assert data["functions_scored"] == 3


def test_single_file_path_is_scanned_under_its_basename(tmp_path: Path) -> None:
    """A file given as PATH is scanned alone and named by its basename.

    The sibling file proves the scan did not widen to the parent folder,
    and the basename proves no directory part of PATH reaches the report.
    Serves PZA-FR-10 and PZA-FR-11.
    """
    root = _tree(tmp_path)
    (root / "pkg" / "other.py").write_text(PY_SOURCE)
    data = _json(str(root / "pkg" / "a.py"))
    assert data["files_scanned"] == 1
    assert [h["file_path"] for h in data["hotspots"]] == ["a.py"]


def test_unreadable_file_is_skipped_and_noted(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """An unreadable file is skipped and counted on stderr, and the scan still succeeds.

    ``Path.read_bytes`` is patched to raise for one file instead of using
    ``chmod 000``, which root ignores, so the test behaves the same in a
    container running as root. The note must go to stderr so that JSON on
    stdout stays parseable. Serves PZA-FR-10.
    """
    root = _tree(tmp_path)
    locked = root / "pkg" / "locked.py"
    locked.write_text(PY_SOURCE)
    read_bytes = Path.read_bytes

    def deny_locked(self: Path) -> bytes:
        if self == locked:
            raise PermissionError(13, "Permission denied", str(self))
        return read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", deny_locked)
    result = runner.invoke(app, ["zombie", str(root), "--format", "json"])
    assert result.exit_code == 0, result.output
    data = json.loads(result.stdout)
    assert data["files_scanned"] == 2
    assert all(h["file_path"] != "pkg/locked.py" for h in data["hotspots"])
    assert "[skipped] 1 unreadable file(s)" in result.stderr


def test_output_is_byte_identical_and_has_no_absolute_path(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    args = ["zombie", str(root), "--format", "json"]
    first = runner.invoke(app, args).stdout
    second = runner.invoke(app, args).stdout
    assert first == second
    body = json.loads(first)
    body.pop("scan_root")
    assert str(tmp_path) not in json.dumps(body)


def test_empty_folder_has_no_index(tmp_path: Path) -> None:
    data = _json(str(tmp_path))
    assert data["zombie_index"] is None and data["band"] is None and data["hotspots"] == []
    assert runner.invoke(app, ["zombie", str(tmp_path)]).exit_code == 0
    assert runner.invoke(app, ["zombie", str(tmp_path), "--fail-above", "100"]).exit_code == 1


def test_fail_above_threshold(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    index = _json(str(root))["zombie_index"]
    assert index is not None and index > 0
    assert runner.invoke(app, ["zombie", str(root), "--fail-above", str(index)]).exit_code == 0
    assert runner.invoke(app, ["zombie", str(root), "--fail-above", str(index - 1)]).exit_code == 1


def test_missing_path_exits_2(tmp_path: Path) -> None:
    assert runner.invoke(app, ["zombie", str(tmp_path / "nope")]).exit_code == 2


def test_scan_writes_nothing(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    before = _snapshot(root)
    runner.invoke(app, ["zombie", str(root)])
    runner.invoke(app, ["zombie", str(root), "--format", "json"])
    assert _snapshot(root) == before


def test_syntax_error_is_counted_and_still_scored(tmp_path: Path) -> None:
    root = _tree(tmp_path)
    (root / "pkg" / "broken.py").write_text("def broken(:\n    pass\n")
    data = _json(str(root))
    assert data["files_with_errors"] == 1
    assert data["files_scanned"] == 3
    assert data["zombie_index"] is not None


def test_rich_output_labels_heuristic(tmp_path: Path) -> None:
    result = runner.invoke(app, ["zombie", str(_tree(tmp_path))])
    assert result.exit_code == 0
    assert "Zombie Index" in result.stdout and "Heuristic" in result.stdout


def _cells(stdout: str, first_cell: str) -> list[str]:
    """Return the cells of the one table row whose first cell is ``first_cell``.

    Matching whole cells, not substrings of the output, is what makes the
    assertions bite: ``swallow`` is a substring of ``swallowed`` and of the
    hint, so a substring check would pass with the Symbol column deleted.
    """
    rows = [
        [cell.strip() for cell in line.strip("│").split("│")]
        for line in stdout.splitlines()
        if line.startswith("│")
    ]
    matches = [row for row in rows if row[0] == first_cell]
    assert len(matches) == 1, stdout
    return matches[0]


def test_rich_output_shows_sub_scores_counts_and_hotspot_row(tmp_path: Path) -> None:
    """The default format carries every part of the report, not only its title.

    Each assertion fails if ``render_rich`` loses the part it names: the
    sub-score table, the counts line, or a column of the hotspot table.
    The wide terminal keeps each row on one line so cells are not wrapped.
    Serves PZA-FR-11.
    """
    result = runner.invoke(app, ["zombie", str(_tree(tmp_path))], env={"COLUMNS": "200"})
    assert result.exit_code == 0, result.output
    assert "Zombie Index: 25 (DRIFTING)" in result.stdout
    assert _cells(result.stdout, "swallowed_pulse") == ["swallowed_pulse", "25", "1", "2", "1.000"]
    assert "2 files scanned, 0 with errors, 2 functions scored" in result.stdout
    assert _cells(result.stdout, "pkg/a.py:2") == [
        "pkg/a.py:2",
        "swallow",
        "swallowed",
        "Handle, re-raise or report the swallowed exception.",
    ]


def test_rich_empty_says_nothing_found(tmp_path: Path) -> None:
    assert "No functions found" in runner.invoke(app, ["zombie", str(tmp_path)]).stdout


ACCESSOR_SOURCE = """
export class Box {
  get value(): number {
    try {
      return load();
    } catch (e) {}
    return 0;
  }
  set value(v: number) {
    try {
      store(v);
    } catch (e) {}
  }
}
"""


def test_rich_output_keeps_bracketed_paths_and_symbols(tmp_path: Path) -> None:
    """Square brackets in a path or symbol are data, not Rich markup (PZA-FR-11)."""
    (tmp_path / "app" / "[id]").mkdir(parents=True)
    (tmp_path / "app" / "[id]" / "x.ts").write_text(ACCESSOR_SOURCE)
    result = runner.invoke(app, ["zombie", str(tmp_path)], env={"COLUMNS": "200"})
    assert result.exit_code == 0, result.output
    assert "app/[id]/x.ts" in result.stdout
    assert "[getter]" in result.stdout and "[setter]" in result.stdout
