"""Integration: the pipeline scores TypeScript with every metric and leaves Python alone.

Four claims are checked end to end through :func:`run_pipeline`. First,
TypeScript fixtures yield a value from each of the nine registered
metrics, so no metric silently skips the new language. Second, the TSX
fixture parses with no syntax error, which proves ``.tsx`` routes to the
TSX grammar rather than the plain TypeScript one that rejects JSX.
Third, every Python fixture still produces the values it produced on
``master`` before the TypeScript work began. Fourth, each function in
``flow.ts``, ``nesting.ts`` and ``conditions.ts`` yields exact structural metric values,
because a metric id appearing says nothing about whether the adapter
built the control-flow tree with the right shape.

The Python baseline is held as one SHA-256 digest and row count per
fixture file rather than every value, because the full list runs to
about a thousand rows. A per-file digest still names the file that
changed. The digests were computed on ``master`` at 78edbdd with the
same canonical form as :func:`_digest_rows`; if one changes, re-run that function
on ``master`` and on the branch and diff the rows to find the value.
Only the files in that table are compared, so a Python fixture added
after ``master`` neither fails the test nor needs a non-``master`` digest.
Serves PZA-FR-3, PZA-FR-5 and PZA-FR-6.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from savviety_instinct.analyze import METRICS_REGISTRY
from savviety_instinct.analyze.pipeline import run_pipeline
from savviety_instinct.config.models import InstinctConfig
from savviety_instinct.core.types import Artifact, ArtifactKind, Language, MetricValue
from savviety_instinct.parse.adapter import get_adapter

FIXTURES = Path(__file__).parent.parent / "fixtures"
"""Root of the shared fixture tree."""

TS_FIXTURES = FIXTURES / "typescript"
"""TypeScript and TSX fixtures written for the adapters."""

PY_FIXTURES = FIXTURES / "python"
"""Python fixtures whose metric values must not move."""

CONFIG = InstinctConfig(scope="personal", suppress=[])
"""A config with no suppressions, so every fixture file is discovered."""

MASTER_PYTHON_DIGESTS: dict[str, tuple[int, str]] = {
    "adversarial/async_generator.py": (
        21,
        "189b5d532010ad7a4fe7fa36a7eb005f95dd99a1961b4421ce2b10c8ae74305b",
    ),
    "adversarial/decorator_stack.py": (
        27,
        "1ec75111dd173bf9e2b5d77a87d95da3d3c9d2e7702c012bab7b2b31bc4abff8",
    ),
    "adversarial/exception_groups.py": (
        15,
        "8f81cd4ec929029b8f973e502c0b4597f5932e8eb3bce9a9a9eca9970fafe00f",
    ),
    "adversarial/generics_pep695.py": (
        27,
        "9e3187a0fcf26822b2a6de587cd5a5367d89451427b427c804b3eedc5bed7a6e",
    ),
    "adversarial/match_statement.py": (
        15,
        "f9a1d43667b598141ac905c5f53ab506f1350bf26036a35dec61dd1e974aa5a3",
    ),
    "adversarial/multi_clause_comp.py": (
        15,
        "5178f440fcd307a3ad26509c722784b715f1129e3d6dd955b26af14093291488",
    ),
    "adversarial/nested_functions.py": (
        15,
        "88459a88db9f0ca977fc865299d520258a62f79143af4ac4238ee918060a4aac",
    ),
    "adversarial/walrus.py": (
        15,
        "d9a974e2b5e01d2cb90ca71edbcdf936278b45646eef9eee3432a46d7f9b6858",
    ),
    "metric_fixtures.py": (
        63,
        "57af111fefa818a3f0fc4293fcc1313395247aa1de66adce6de76d7e011e3170",
    ),
    "modules/at_min_sample.py": (
        123,
        "284fa9807ebad20ed4ffa23a69113bc39f7478a9819615df6e28043807e13bd1",
    ),
    "modules/at_threshold.py": (
        129,
        "77242372c223baa6b271d8d61e4ad02c68cc0cf0f8310df6b428a335c635c4e7",
    ),
    "modules/bimodal.py": (
        51,
        "2eb7ec91777b85fe38c61d32913951083e949db8f3a0192079fdf39ee791c519",
    ),
    "modules/empty.py": (
        3,
        "607cfdfa601e11707aa4c5c9782ef8c679c25cfd1a9c9a226b53a3b38f77c200",
    ),
    "modules/large_sample.py": (
        195,
        "cd8794eb3da35f67b11c8d75064dc787ffee8ddc3d48dd1988d5d86a536fbe97",
    ),
    "modules/real_work.py": (
        33,
        "388a24ec4c44154a1bc76b5c13d43466b30aeb3a2f4af1acb622e782386c7345",
    ),
    "modules/single.py": (
        9,
        "53f0dddb09fe692eb694df5475f869faf8c2b6aa797a14f63956a7aa9c9f0288",
    ),
    "modules/trivial_facade.py": (
        45,
        "2aa2c4e526e1e655d39417303ddbd1a1902d32aa0c9754e9e18baf122acf7c40",
    ),
    "modules/uniform.py": (
        63,
        "c7984495d0b028f5b6dbfbb7d5f2edaacb5effb88ad849d24acbfbb25f0249f6",
    ),
    "nested_control_flow.py": (
        39,
        "933eb39dd71788b095318bbd70255b7ffc779d9ad5b9b6b72589bbce8d804995",
    ),
    "same_shape_different_names.py": (
        15,
        "0a30f3b3668841db95d2d36103071bb12572883779446d5c8c609721ea1d5655",
    ),
    "simple_module.py": (
        15,
        "152ff62cbf72d7d2bffeee5c930e500f95e467014c4d5636a4c6c435c5522ad5",
    ),
    "two_classes_shared_method.py": (
        27,
        "171c38545e13318fd5f7c04a7ad51c162be8724a93d5d83aa202261007eeee7a",
    ),
    "with_class.py": (
        21,
        "080669f8d7ff4f11fb8af202b6d3640a0815a0891b0cbc8639bbb916825ee09e",
    ),
}
"""Row count and SHA-256 of the canonical metric rows per Python fixture, from ``master``.

``syntax_error.py`` is absent because the pipeline skips it on both sides."""

STRUCTURAL_METRIC_IDS = (
    "cognitive_complexity",
    "cyclomatic_complexity",
    "npath",
    "max_nesting_depth",
)
"""The four metrics pinned per function, in the column order of :data:`TS_STRUCTURAL_VALUES`.

These are the metrics whose value depends on the shape of the
control-flow tree, which is what the TypeScript adapter can get wrong."""

TS_STRUCTURAL_VALUES: dict[tuple[str, str], tuple[int, int, int, int]] = {
    # if / else if / else, emitted as flat siblings [if, elif, else].
    # cognitive:  if +1, else if +1, else +1 = 3 (Sonar agrees).
    # cyclomatic: if, else if = 2 decisions, + 1 = 3.
    # npath:      1 (condition) + 1 (if body) + (1 + 1) (else if) + 1 (else) = 5.
    # nesting:    one block level.
    ("flow.ts", "branches"): (3, 3, 5, 1),
    # for, for...of, while, do...while as four siblings; do...while maps to WHILE.
    # cognitive:  +1 each = 4 (Sonar agrees).
    # cyclomatic: 4 loops + 1 = 5.
    # npath:      each loop is 1 + 1 (body) + 1 (skip) = 3; in sequence 3^4 = 81.
    # nesting:    one block level.
    ("flow.ts", "loops"): (4, 5, 81, 1),
    # try / catch, emitted as [try, except].
    # cognitive:  try +0, catch +1 = 1 (Sonar agrees).
    # cyclomatic: catch + 1 = 2.
    # npath:      1 (try body) + 1 (catch body) = 2.
    # nesting:    one block level.
    ("flow.ts", "guarded"): (1, 2, 2, 1),
    # switch with arms `case 1`, `case 2`, `default`: [match, case, case, case].
    # cognitive:  the switch +1, arms +0 = 1 (Sonar agrees).
    # cyclomatic: 3 CASE arms + 1 = 4. `default` maps to CASE by owner decision,
    #             so it counts here; Sonar would not count it and gives 3.
    # npath:      MATCH and CASE fall through to the metric's fallback of 1.
    # nesting:    MATCH and CASE are not block kinds in max_nesting_depth, so 0.
    ("flow.ts", "pick"): (1, 4, 1, 0),
    # Two sequential ternaries and one boolean expression:
    # [ternary, ternary, boolean_sequence].
    # cognitive:  +1 +1 +1 = 3. The engine counts the whole `??`/`&&`/`||`
    #             expression as one group; Sonar counts each run of like
    #             operators.
    # cyclomatic: 3 decisions + 1 = 4.
    # npath:      3 * 3 * 2 = 18.
    # nesting:    expression-level nodes add no depth, so 0.
    ("flow.ts", "pickValue"): (3, 4, 18, 0),
    # switch whose first arm holds an `if` and whose second holds a switch:
    # [match, case[if], case[match, case, case], case].
    # cognitive:  outer switch +1; `if` in an arm, nesting 1: +2; inner switch
    #             in an arm, nesting 1: +2; total 5 (Sonar agrees). A CASE that
    #             did not deepen nesting would give 3.
    # cyclomatic: 5 CASE arms + 1 `if` = 6 decisions, + 1 = 7.
    # npath:      top-level MATCH and CASE take the fallback of 1 and their
    #             children are not walked, so 1.
    # nesting:    only the `if` is a block kind, so 1.
    ("nesting.ts", "nestedSwitch"): (5, 7, 1, 1),
    # `a > 0 ? (b > 0 ? 1 : 2) : 3`, emitted as two sibling TERNARY nodes.
    # cognitive:  +1 +1 = 2. Sonar gives 3 (outer +1, inner +1 and +1 for
    #             nesting): the adapter does not hang the inner ternary under
    #             the outer one, which the milestone review recorded as F-4
    #             and left unfixed. This row pins today's value, so the fix
    #             for F-4 must change it to 3.
    # cyclomatic: 2 decisions + 1 = 3.
    # npath:      3 * 3 = 9.
    # nesting:    expression-level nodes add no depth, so 0.
    ("nesting.ts", "nestedTernary"): (2, 3, 9, 0),
    # try / catch with an `if` in the catch body: [try, except[if]].
    # cognitive:  catch +1; `if` at nesting 1: +2; total 3 (Sonar agrees).
    # cyclomatic: catch, if = 2 decisions, + 1 = 3.
    # npath:      1 (try body) + catch body, where the `if` is 1 + 1 + 1 = 3;
    #             total 4.
    # nesting:    catch is level 1 and the `if` inside it is level 2.
    ("nesting.ts", "catchWithIf"): (3, 3, 4, 2),
    # try / catch / finally with an `if` in the finally block: [try, except, if].
    # `finally` has no kind of its own; its contents are siblings of the try.
    # cognitive:  catch +1; `if` at nesting 0: +1; total 2 (Sonar agrees:
    #             `finally` adds no nesting).
    # cyclomatic: catch, if = 2 decisions, + 1 = 3.
    # npath:      try / catch is 1 + 1 = 2; the `if` is 1 + 1 + 1 = 3; in
    #             sequence 2 * 3 = 6. An unwalked `finally` would give 2.
    # nesting:    one block level.
    ("nesting.ts", "finallyWithIf"): (2, 3, 6, 1),
    # `if (a && b)`, `while (a || b)` and `switch (a ? 1 : 2)` with two arms.
    # Each header expression is emitted as a sibling after its statement:
    # [if, boolean_sequence, while, boolean_sequence, match, ternary, case, case].
    # cognitive:  if +1, `&&` +1, while +1, `||` +1, switch +1, ternary +1 = 6
    #             (Sonar agrees). An unwalked header loses 1 per header.
    # cyclomatic: if, `&&`, while, `||`, ternary, 2 CASE arms = 7 decisions,
    #             + 1 = 8.
    # npath:      the `if` is 2 (condition, +1 for the `&&` that follows it)
    #             + 1 (body) + 1 (no else) = 4; the while is 3; the `||` is not
    #             next to an `if`, so it stands alone at 2; MATCH and CASE are
    #             1; the ternary is 3. In sequence 4 * 3 * 2 * 3 = 72.
    # nesting:    one block level.
    ("conditions.ts", "headers"): (6, 8, 72, 1),
    # `return a ?? b ?? c;`: [boolean_sequence], the whole chain as one group.
    # cognitive:  +1 (Sonar agrees: one run of like operators).
    # cyclomatic: 1 decision + 1 = 2.
    # npath:      a standalone boolean sequence is 2.
    # nesting:    expression-level nodes add no depth, so 0.
    # If `??` stopped counting as a boolean operator this row would be (0, 1, 1, 0).
    ("conditions.ts", "nullish"): (1, 2, 2, 0),
}
"""Expected (cognitive, cyclomatic, npath, max nesting) per (fixture file, function).

The values follow the metric engine's own arithmetic, which is Sonar's
cognitive-complexity rules plus the approximations each metric module
documents; the comment above each row works the sum and says where it
departs from Sonar. Exact values are pinned rather than bounds because a
wrong tree shape (a body hung as a sibling instead of a child) or a
wrong rule flag changes a value by one or two, which a bound would let
through."""


def _row(root: Path, artifact: Artifact, metric: MetricValue) -> tuple[str, str]:
    """Return (fixture path relative to `root`, canonical text of one metric row).

    The module artifact is named by its absolute path, so the relative path
    replaces it to keep the digest independent of the checkout location.
    """
    rel = Path(artifact.source_range.file_path).relative_to(root).as_posix()
    name = rel if artifact.kind is ArtifactKind.MODULE else artifact.name
    line = (
        f"{artifact.kind.value}|{artifact.enclosing_scope}|{name}|"
        f"{artifact.source_range.line_start}|{metric.metric_id}={metric.value!r}"
    )
    return rel, line


def _digest_rows(root: Path) -> dict[str, tuple[int, str]]:
    """Run the pipeline over `root`; return row count and digest per fixture file.

    Rows are hashed in pipeline order, which is deterministic (sorted
    discovery, module first, registry order), so ordering changes also
    show up as a changed digest.
    """
    rows, _ = run_pipeline(root, CONFIG)
    per_file: dict[str, list[str]] = {}
    for artifact, metric in rows:
        rel, line = _row(root, artifact, metric)
        per_file.setdefault(rel, []).append(line)
    return {
        rel: (len(lines), hashlib.sha256("\n".join(lines).encode()).hexdigest())
        for rel, lines in per_file.items()
    }


def test_typescript_fixtures_yield_every_registered_metric() -> None:
    """Every one of the nine metrics produces at least one TypeScript value."""
    assert len(METRICS_REGISTRY) == 9
    rows, summary = run_pipeline(TS_FIXTURES, CONFIG)
    seen = {m.metric_id for artifact, m in rows if artifact.language is Language.TYPESCRIPT}
    assert seen == {m.id for m in METRICS_REGISTRY}
    assert summary.files_parsed >= 6


def test_tsx_fixture_reports_no_syntax_error() -> None:
    """The ``.tsx`` route uses the TSX grammar, so JSX parses cleanly."""
    path = TS_FIXTURES / "component.tsx"
    result = get_adapter(path.suffix).parse_path(path)
    assert result.errors == ()
    assert result.ok
    assert result.functions


def test_tsx_fixture_is_scored_by_the_pipeline() -> None:
    """The pipeline emits rows for the TSX fixture rather than skipping it."""
    path = TS_FIXTURES / "component.tsx"
    rows, summary = run_pipeline(path, CONFIG)
    assert list(rows)
    assert summary.files_parsed == 1
    assert summary.files_skipped == 0


@pytest.mark.parametrize(
    ("fixture", "function"),
    sorted(TS_STRUCTURAL_VALUES),
    ids=[f"{fixture}::{function}" for fixture, function in sorted(TS_STRUCTURAL_VALUES)],
)
def test_typescript_function_has_exact_structural_values(fixture: str, function: str) -> None:
    """Each fixture function yields the exact values in :data:`TS_STRUCTURAL_VALUES`.

    One case per function, so a failure names the function whose
    control-flow tree or rule changed.
    """
    rows, _ = run_pipeline(TS_FIXTURES / fixture, CONFIG)
    values = {
        metric.metric_id: metric.value
        for artifact, metric in rows
        if artifact.kind is ArtifactKind.FUNCTION and artifact.name == function
    }
    actual = tuple(values[metric_id] for metric_id in STRUCTURAL_METRIC_IDS)
    assert actual == TS_STRUCTURAL_VALUES[(fixture, function)]


def test_structural_table_covers_every_fixture_function() -> None:
    """Every function in ``flow.ts``, ``nesting.ts`` and ``conditions.ts`` has a row in the table.

    Without this, a function added to one of these fixtures would go
    unpinned and nothing would say so.
    """
    for fixture in ("flow.ts", "nesting.ts", "conditions.ts"):
        rows, _ = run_pipeline(TS_FIXTURES / fixture, CONFIG)
        found = {
            (fixture, artifact.name)
            for artifact, _ in rows
            if artifact.kind is ArtifactKind.FUNCTION
        }
        pinned = {key for key in TS_STRUCTURAL_VALUES if key[0] == fixture}
        assert found == pinned


def test_python_fixture_values_match_master() -> None:
    """Adding TypeScript support leaves every Python fixture's metric values unchanged.

    Only the baseline's own files are compared: a fixture added after
    ``master`` has no ``master`` value to hold it to, and a baseline file
    that goes missing still fails because its lookup yields ``None``.
    """
    actual = _digest_rows(PY_FIXTURES)
    assert {rel: actual.get(rel) for rel in MASTER_PYTHON_DIGESTS} == MASTER_PYTHON_DIGESTS


def _function_metric_values(path: Path) -> dict[str, dict[str, float | int | str]]:
    """Run the pipeline over one file; return metric values keyed by function name."""
    rows, _ = run_pipeline(path, CONFIG)
    values: dict[str, dict[str, float | int | str]] = {}
    for artifact, metric in rows:
        if artifact.kind is ArtifactKind.FUNCTION:
            values.setdefault(artifact.name, {})[metric.metric_id] = metric.value
    return values


def test_functions_sharing_a_line_keep_their_own_metrics(tmp_path: Path) -> None:
    """Two functions on one line score the same as the same two on two lines.

    Both functions on the shared line have the same line-based source
    range, so a lookup by range alone gave the complex one the trivial
    one's values. The second assertion guards against the test passing
    because both layouts are wrong in the same way.
    """
    trivial = "const trivial = () => 1;"
    branchy = (
        "const branchy = (a: number, b: number) => "
        "{ if (a) { if (b) { return 1; } } for (;;) { if (a && b) { break; } } return 0; };"
    )
    one_line = tmp_path / "one" / "pair.ts"
    two_lines = tmp_path / "two" / "pair.ts"
    one_line.parent.mkdir()
    two_lines.parent.mkdir()
    one_line.write_text(f"{trivial} {branchy}\n")
    two_lines.write_text(f"{trivial}\n{branchy}\n")

    together = _function_metric_values(one_line)
    apart = _function_metric_values(two_lines)

    assert set(together) == {"trivial", "branchy"}
    assert together == apart
    assert (
        together["branchy"]["cyclomatic_complexity"] > together["trivial"]["cyclomatic_complexity"]
    )
