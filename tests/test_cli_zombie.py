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

#: The Typer test runner every test invokes the app through.
runner = CliRunner()

#: Python source of one function with a ``pass``-only ``except`` inside a loop.
PY_SOURCE = """
def swallow(items):
    total = 0
    for item in items:
        try:
            total += int(item)
        except Exception:
            pass
    return total
"""

#: TypeScript source of one function with a single ``if``.
TS_SOURCE = """
export function pick(a: number, b: number): number {
  if (a > b) {
    return a;
  }
  return b;
}
"""

#: The top-level keys of the JSON report, in the order they must appear.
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
    """Write ``pkg/a.py`` and ``pkg/sub/b.ts`` under `root` and return `root`."""
    (root / "pkg" / "sub").mkdir(parents=True)
    (root / "pkg" / "a.py").write_text(PY_SOURCE)
    (root / "pkg" / "sub" / "b.ts").write_text(TS_SOURCE)
    return root


def _json(*args: str) -> dict:
    """Run ``instinct zombie`` with `args` and ``--format json``; return the parsed report."""
    result = runner.invoke(app, ["zombie", *args, "--format", "json"])
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout)


def _snapshot(root: Path) -> dict[str, tuple[int, str]]:
    """Return the size and SHA-256 of every file under `root`, keyed by relative path."""
    return {
        p.relative_to(root).as_posix(): (
            p.stat().st_size,
            hashlib.sha256(p.read_bytes()).hexdigest(),
        )
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def test_json_key_set_and_order(tmp_path: Path) -> None:
    """The JSON report has exactly :data:`KEYS` in order, five sub-scores and the scan root."""
    data = _json(str(_tree(tmp_path)))
    assert list(data) == KEYS
    assert data["heuristic"] is True
    assert len(data["sub_scores"]) == 5
    assert data["scan_root"] == str(tmp_path)


def test_paths_are_relative_with_forward_slashes(tmp_path: Path) -> None:
    """Hotspot paths are relative to the scan root and use forward slashes."""
    data = _json(str(_tree(tmp_path)))
    paths = {h["file_path"] for h in data["hotspots"]}
    assert paths
    assert all(not p.startswith("/") and "\\" not in p for p in paths)
    assert "pkg/a.py" in paths


def test_top_limits_hotspots(tmp_path: Path) -> None:
    """``--top 0`` empties the hotspot list that the default leaves non-empty."""
    root = _tree(tmp_path)
    assert len(_json(str(root))["hotspots"]) >= 1
    assert _json(str(root), "--top", "0")["hotspots"] == []


def test_lang_filters(tmp_path: Path) -> None:
    """``--lang`` limits the scan to that language; no ``--lang`` scans both files."""
    root = _tree(tmp_path)
    py = _json(str(root), "--lang", "python")
    ts = _json(str(root), "--lang", "typescript")
    assert py["languages"] == ["python"] and py["files_scanned"] == 1
    assert ts["languages"] == ["typescript"] and ts["files_scanned"] == 1
    assert _json(str(root))["files_scanned"] == 2


def test_unknown_lang_is_usage_error(tmp_path: Path) -> None:
    """An unknown ``--lang`` value exits 2."""
    result = runner.invoke(app, ["zombie", str(_tree(tmp_path)), "--lang", "ruby"])
    assert result.exit_code == 2


def test_unknown_format_is_usage_error(tmp_path: Path) -> None:
    """An unknown ``--format`` value exits 2."""
    result = runner.invoke(app, ["zombie", str(_tree(tmp_path)), "--format", "xml"])
    assert result.exit_code == 2


def test_skip_list_and_declaration_files_are_not_scanned(tmp_path: Path) -> None:
    """Files in skip-list directories and ``.d.ts`` files are not counted as scanned."""
    root = _tree(tmp_path)
    for skipped in ("node_modules", ".next", "dist", "build", ".venv"):
        (root / skipped).mkdir()
        (root / skipped / "x.py").write_text(PY_SOURCE)
    (root / "types.d.ts").write_text("export declare function f(): void;\n")
    assert _json(str(root))["files_scanned"] == 2


def _tree_with_tests(root: Path) -> Path:
    """Add one file in each test, docs and example location to :func:`_tree`; return `root`."""
    _tree(root)
    for directory in ("tests", "test", "__tests__", "docs", "examples"):
        (root / "pkg" / directory).mkdir()
        (root / "pkg" / directory / "helper.py").write_text(PY_SOURCE)
    for name in ("test_a.py", "a_test.py", "conftest.py", "b.test.ts", "b.spec.tsx"):
        (root / "pkg" / name).write_text(TS_SOURCE if "." in Path(name).stem else PY_SOURCE)
    return root


def test_test_docs_and_example_files_are_not_scanned_by_default(tmp_path: Path) -> None:
    """Only the two source files are scanned; the ten test, docs and example files are not."""
    assert _json(str(_tree_with_tests(tmp_path)))["files_scanned"] == 2


def test_include_tests_scans_test_docs_and_example_files(tmp_path: Path) -> None:
    """``--include-tests`` brings every skipped test, docs and example file back."""
    assert _json(str(_tree_with_tests(tmp_path)), "--include-tests")["files_scanned"] == 12


def test_a_test_file_or_directory_given_as_path_is_scanned(tmp_path: Path) -> None:
    """The skip applies below PATH only, so naming a test file or folder scans it."""
    root = _tree_with_tests(tmp_path)
    assert _json(str(root / "pkg" / "tests"))["files_scanned"] == 1
    assert _json(str(root / "pkg" / "test_a.py"))["files_scanned"] == 1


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
        """Raise ``PermissionError`` for the locked file and read every other file."""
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
    """Two runs print the same JSON, and only ``scan_root`` holds the absolute path."""
    root = _tree(tmp_path)
    args = ["zombie", str(root), "--format", "json"]
    first = runner.invoke(app, args).stdout
    second = runner.invoke(app, args).stdout
    assert first == second
    body = json.loads(first)
    body.pop("scan_root")
    assert str(tmp_path) not in json.dumps(body)


def test_empty_folder_has_no_index(tmp_path: Path) -> None:
    """An empty folder gives no index, exits 0, and exits 1 under ``--fail-above``."""
    data = _json(str(tmp_path))
    assert data["zombie_index"] is None and data["band"] is None and data["hotspots"] == []
    assert runner.invoke(app, ["zombie", str(tmp_path)]).exit_code == 0
    assert runner.invoke(app, ["zombie", str(tmp_path), "--fail-above", "100"]).exit_code == 1


def test_fail_above_threshold(tmp_path: Path) -> None:
    """``--fail-above`` exits 0 at the index and 1 one below it."""
    root = _tree(tmp_path)
    index = _json(str(root))["zombie_index"]
    assert index is not None and index > 0
    assert runner.invoke(app, ["zombie", str(root), "--fail-above", str(index)]).exit_code == 0
    assert runner.invoke(app, ["zombie", str(root), "--fail-above", str(index - 1)]).exit_code == 1


def test_missing_path_exits_2(tmp_path: Path) -> None:
    """A path that does not exist exits 2."""
    assert runner.invoke(app, ["zombie", str(tmp_path / "nope")]).exit_code == 2


def test_scan_writes_nothing(tmp_path: Path) -> None:
    """The scanned tree has the same files and contents after a rich and a JSON run."""
    root = _tree(tmp_path)
    before = _snapshot(root)
    runner.invoke(app, ["zombie", str(root)])
    runner.invoke(app, ["zombie", str(root), "--format", "json"])
    assert _snapshot(root) == before


def test_syntax_error_is_counted_and_still_scored(tmp_path: Path) -> None:
    """A file with a syntax error is counted and the scan still has an index."""
    root = _tree(tmp_path)
    (root / "pkg" / "broken.py").write_text("def broken(:\n    pass\n")
    data = _json(str(root))
    assert data["files_with_errors"] == 1
    assert data["files_scanned"] == 3
    assert data["zombie_index"] is not None


def test_rich_output_labels_heuristic(tmp_path: Path) -> None:
    """The rich output names the Zombie Index and carries the heuristic label."""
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
    """The rich output for an empty folder says no functions were found."""
    assert "No functions found" in runner.invoke(app, ["zombie", str(tmp_path)]).stdout


#: TypeScript class with a getter and a setter of one name, each with an empty ``catch``.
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


BLACK_HOLE_SOURCE = """
def tangle(a, b, c, d, e, f, g):
    total = 0
    if a:
        if b:
            if c:
                if d:
                    if e:
                        if f:
                            if g:
                                total += 1
    return total
"""
"""One undocumented function whose cognitive complexity is above 25.

Seven nested ``if`` statements score 28, while the path count stays at 8,
far under the NPATH threshold, so only the cognitive metric can trip the
black-hole signal.
"""

BLACK_HOLE_METHOD_SOURCE = """
class Engine:
    def run(self, a, b, c, d, e, f, g):
        total = 0
        if a:
            if b:
                if c:
                    if d:
                        if e:
                            if f:
                                if g:
                                    total += 1
        return total
"""
"""The same nesting as :data:`BLACK_HOLE_SOURCE`, as a method inside a class."""

RAVIOLI_SOURCE = """
def one(x):
    return helper(x)


def two(x):
    return helper(x)


def three(x):
    return helper(x)


def helper(x):
    y = x + 1
    z = y * 2
    return z - x
"""
"""A file in which three of four functions only forward to another: a ratio of 0.75."""


def _sub_score(data: dict, name: str) -> dict:
    """Return the one sub-score row called ``name`` from a JSON report."""
    matches = [row for row in data["sub_scores"] if row["name"] == name]
    assert len(matches) == 1, data["sub_scores"]
    return matches[0]


def _metric_tree(root: Path) -> Path:
    """Build a tree in which every metric-driven sub-score trips exactly once per file.

    Each file sits in a subdirectory, the ravioli file two levels down, so
    the scan must match metric rows to parsed functions and files under
    relative paths that differ from the basename.
    """
    (root / "pkg" / "sub").mkdir(parents=True)
    (root / "pkg" / "deep.py").write_text(BLACK_HOLE_SOURCE)
    (root / "pkg" / "svc.py").write_text(BLACK_HOLE_METHOD_SOURCE)
    (root / "pkg" / "sub" / "thin.py").write_text(RAVIOLI_SOURCE)
    return root


def test_scan_metrics_trip_black_hole_on_a_function(tmp_path: Path) -> None:
    """A function over the cognitive threshold reaches the report as a black hole.

    The other CLI tests assert only ``swallowed_pulse``, which reads parse
    data alone, so they pass when the scan hands the report no metric rows.
    This one fails then: with no rows the count is 0 and no hotspot is
    listed. The plain hint, not the NPATH-only one, shows the cognitive
    value is what tripped. Serves PZA-FR-10 and PZA-FR-11.
    """
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "deep.py").write_text(BLACK_HOLE_SOURCE)
    data = _json(str(tmp_path))
    black_holes = _sub_score(data, "cognitive_black_holes")
    assert (black_holes["tripped"], black_holes["eligible"]) == (1, 1)
    undocumented = _sub_score(data, "undocumented_complexity")
    assert (undocumented["tripped"], undocumented["eligible"]) == (1, 1)
    assert [(h["file_path"], h["qualname"], h["signals"]) for h in data["hotspots"]] == [
        ("pkg/deep.py", "tangle", ["black_hole", "undocumented"])
    ]
    assert data["hotspots"][0]["hint"].startswith(
        "Split it: its complexity or path count is beyond review."
    )


def test_scan_metrics_trip_black_hole_on_a_method(tmp_path: Path) -> None:
    """A method over the cognitive threshold is matched to its metric rows.

    Metric rows are keyed by the enclosing scope as well as the name and
    range, so a scan that built the key without the class would leave
    every method reading as not tripped. Serves PZA-FR-10 and PZA-FR-11.
    """
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "svc.py").write_text(BLACK_HOLE_METHOD_SOURCE)
    data = _json(str(tmp_path))
    black_holes = _sub_score(data, "cognitive_black_holes")
    assert (black_holes["tripped"], black_holes["eligible"]) == (1, 1)
    assert _sub_score(data, "undocumented_complexity")["tripped"] == 1
    assert [(h["file_path"], h["qualname"], h["signals"]) for h in data["hotspots"]] == [
        ("pkg/svc.py", "Engine.run", ["black_hole", "undocumented"])
    ]


def test_scan_metrics_trip_ravioli_on_a_file_in_a_subdirectory(tmp_path: Path) -> None:
    """A file whose trivial delegation ratio is above 0.40 trips ``ravioli_bimodal``.

    File-level rows are matched by relative path, so the file sits two
    levels below the scan root, where that path is not its basename.
    Serves PZA-FR-10 and PZA-FR-11.
    """
    (tmp_path / "pkg" / "sub").mkdir(parents=True)
    (tmp_path / "pkg" / "sub" / "thin.py").write_text(RAVIOLI_SOURCE)
    ravioli = _sub_score(_json(str(tmp_path)), "ravioli_bimodal")
    assert (ravioli["tripped"], ravioli["eligible"]) == (1, 1)


def test_scan_metrics_count_each_file_once_across_a_tree(tmp_path: Path) -> None:
    """Across several files each metric row lands on its own function or file.

    Scanning the three files together guards against rows from one file
    being attached to another, or counted for every file: the two black
    holes, the two undocumented functions and the one ravioli file must
    each be counted once. Serves PZA-FR-10 and PZA-FR-11.
    """
    data = _json(str(_metric_tree(tmp_path)))
    counts = {row["name"]: (row["tripped"], row["eligible"]) for row in data["sub_scores"]}
    assert counts["cognitive_black_holes"] == (2, 6)
    assert counts["undocumented_complexity"] == (2, 2)
    assert counts["ravioli_bimodal"] == (1, 3)
    assert [(h["file_path"], h["qualname"]) for h in data["hotspots"]] == [
        ("pkg/deep.py", "tangle"),
        ("pkg/svc.py", "Engine.run"),
    ]


def test_deeply_nested_file_is_measured_and_fails_the_gate(tmp_path: Path) -> None:
    """800 nested ``if`` blocks are measured, not skipped and scored as clean.

    The depth is far past Python's default recursion limit of 1,000 frames
    for a walk that recurses per nesting level. Such a walk raised
    ``RecursionError``; catching it left the function scored with no
    metric rows, so the deepest code in the tree read as HEALTHY and
    passed ``--fail-above``. The function must trip the black-hole rule,
    appear as a hotspot and fail the gate, and the other file must still
    be reported.
    """
    depth = 800
    deep = (
        "export function deep(a: number): number {\n"
        + "if (a) {\n" * depth
        + "a += 1;\n"
        + "}\n" * depth
        + "return a;\n}\n"
    )
    (tmp_path / "deep.ts").write_text(deep)
    (tmp_path / "ok.ts").write_text(TS_SOURCE)

    data = _json(str(tmp_path))

    assert data["files_scanned"] == 2
    assert data["files_with_errors"] == 0
    assert data["functions_scored"] == 2
    assert _sub_score(data, "cognitive_black_holes")["tripped"] == 1
    assert ("deep.ts", "deep") in [(h["file_path"], h["qualname"]) for h in data["hotspots"]]
    assert runner.invoke(app, ["zombie", str(tmp_path), "--fail-above", "1"]).exit_code == 1


#: TypeScript source of eight ``if`` statements in a row, each with an ``if`` inside it.
#: Cognitive complexity 24 and NPATH 390625, so it is a black hole under both
#: the cognitive floor of 15 and the NPATH threshold of 200.
_EIGHT_NESTED_IFS = " ".join(["if (x) { if (x) { w(); } }"] * 8)


def _hotspot_names(tmp_path: Path, source: str) -> list[str]:
    """Scan one TypeScript file and return the qualified names of its hotspots."""
    (tmp_path / "a.ts").write_text(source, encoding="utf-8")
    result = runner.invoke(app, ["zombie", str(tmp_path), "--format", "json"])
    assert result.exit_code == 0, result.output
    return [h["qualname"] for h in json.loads(result.stdout)["hotspots"] if h["kind"] == "function"]


def test_same_line_functions_with_different_names_keep_their_own_metrics(tmp_path: Path) -> None:
    """A complex function after a trivial one on the same line is still a black hole."""
    source = f"function innocent() {{ return 0; }} function risk(x) {{ {_EIGHT_NESTED_IFS} }}\n"
    assert _hotspot_names(tmp_path, source) == ["risk"]


def test_same_line_accessor_pair_keeps_its_own_metrics(tmp_path: Path) -> None:
    """A one-line get/set pair shares name, class and lines; the column tells them apart."""
    source = f"class C {{ get v() {{ return 0; }} set v(x) {{ {_EIGHT_NESTED_IFS} }} }}\n"
    names = _hotspot_names(tmp_path, source)
    assert len(names) == 1 and names[0].startswith("C.v")


def test_same_line_same_name_methods_keep_their_own_metrics(tmp_path: Path) -> None:
    """Two object-literal methods named alike on one line do not share metrics."""
    source = (
        f"const o = {{ m() {{ return 0; }} }}; const p = {{ m(x) {{ {_EIGHT_NESTED_IFS} }} }};\n"
    )
    names = _hotspot_names(tmp_path, source)
    assert len(names) == 1 and names[0].startswith("m")


def test_comment_before_else_block_does_not_hide_its_control_flow(tmp_path: Path) -> None:
    """A comment between ``else`` and its block leaves the branch measured."""
    for comment in ("/* note */", "// note\n"):
        source = f"function risk(x) {{ if (x) {{}} else {comment} {{ {_EIGHT_NESTED_IFS} }} }}\n"
        assert _hotspot_names(tmp_path, source) == ["risk"]


def test_comment_before_else_if_does_not_hide_its_control_flow(tmp_path: Path) -> None:
    """A comment between ``else`` and ``if`` leaves the ``else if`` arm measured."""
    for comment in ("/* note */", "// note\n"):
        source = (
            f"function risk(x) {{ if (x) {{}} else {comment} if (x) {{ {_EIGHT_NESTED_IFS} }} }}\n"
        )
        assert _hotspot_names(tmp_path, source) == ["risk"]


def test_wrapped_function_values_are_scanned(tmp_path: Path) -> None:
    """A function value in parentheses, a cast or ``!`` is still a scanned Function."""
    arrow = f"((x) => {{ {_EIGHT_NESTED_IFS} }})"
    for value in (
        arrow,
        f"(function (x) {{ {_EIGHT_NESTED_IFS} }})",
        f"{arrow} as Handler",
        f"{arrow} satisfies Handler",
        f"{arrow}!",
    ):
        assert _hotspot_names(tmp_path, f"const risk = {value};\n") == ["risk"], value


def test_private_arrow_field_and_private_method_are_scanned(tmp_path: Path) -> None:
    """A ``#name`` arrow field is a Function like a ``#name`` method, ``#`` kept."""
    source = f"class A {{\n  #field = (x) => {{ {_EIGHT_NESTED_IFS} }};\n  #method(x) {{ {_EIGHT_NESTED_IFS} }}\n}}\n"
    assert _hotspot_names(tmp_path, source) == ["A.#field", "A.#method"]


def test_one_very_deep_expression_does_not_kill_the_scan(tmp_path: Path) -> None:
    """A function holding one very deep expression is hashed and scored.

    A chain of 200,000 operators nests one tree level per operator.
    Printing that tree with ``str(node)`` recursed natively and ended the
    process with SIGSEGV, which no handler can catch, so a regression shows
    as the test run dying here and not as a failed assertion. One file per
    adapter, because each hashed with ``str(node)``.
    """
    chain = " + ".join(["a"] * 200_000)
    (tmp_path / "deep.ts").write_text(f"function deep(a) {{ return {chain}; }}\n")
    (tmp_path / "deep.py").write_text(f"def deep(a):\n    return {chain}\n")

    data = _json(str(tmp_path))

    assert data["files_scanned"] == 2
    assert data["files_with_errors"] == 0
    assert data["functions_scored"] == 2


def test_swallowed_hotspot_lists_its_handler_lines(tmp_path: Path) -> None:
    """A swallowed hotspot names the handler's lines in JSON and in the table.

    The handler has no complexity of its own, so the JSON carries ``null``
    for it and the table leaves that cell empty. Serves PZA-FR-9 and
    PZA-FR-11.
    """
    root = str(_tree(tmp_path))
    (hotspot,) = (h for h in _json(root)["hotspots"] if h["qualname"] == "swallow")
    assert hotspot["inner"] == [
        {
            "line_start": 7,
            "line_end": 8,
            "kind": "swallowed",
            "cognitive": None,
            "share_percent": None,
        }
    ]
    result = runner.invoke(app, ["zombie", root], env={"COLUMNS": "200"})
    assert _cells(result.stdout, "lines 7-8") == ["lines 7-8", "swallowed", "", ""]
