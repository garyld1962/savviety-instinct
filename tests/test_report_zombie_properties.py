"""Property tests for the Zombie Index: range and order independence.

Hypothesis builds random scans of Functions, Classes and metric rows, so
the range of the index and its indifference to input order are checked
over inputs no hand-written case would cover. Serves PZA-FR-8.
"""

from __future__ import annotations

import random

from hypothesis import given, settings
from hypothesis import strategies as st

from savviety_instinct.core.types import (
    Artifact,
    ArtifactKind,
    Confidence,
    Language,
    MetricValue,
    SourceRange,
)
from savviety_instinct.parse.types import (
    ClassDefNode,
    DocQualityKind,
    FunctionDefNode,
    ParseResult,
)
from savviety_instinct.report.zombie import ZombieReport, compute

#: One metric row: the artifact and a metric value for it.
Row = tuple[Artifact, MetricValue]

#: The file paths every generated scan uses, with the language of each.
_FILES = {
    "a.py": Language.PYTHON,
    "b.py": Language.PYTHON,
    "c.ts": Language.TYPESCRIPT,
}


def _value(metric_id: str, value: float) -> MetricValue:
    """Build a high-confidence metric value."""
    return MetricValue(
        metric_id=metric_id, value=value, metric_version="1", confidence=Confidence.HIGH
    )


@st.composite
def _function(draw: st.DrawFn, file_path: str, line: int) -> tuple[FunctionDefNode, list[Row]]:
    """Draw a Function at `line` of `file_path` with its cognitive-complexity and NPath rows."""
    fn = FunctionDefNode(
        name=f"f{line}",
        qualified_name=f"f{line}",
        enclosing_class=None,
        source_range=SourceRange(file_path=file_path, line_start=line, line_end=line + 1),
        ast_hash=draw(st.sampled_from(["h1", "h2", "h3", f"u{file_path}{line}"])),
        parameter_names=(),
        statement_count=draw(st.integers(0, 12)),
        silent_handlers=tuple(
            SourceRange(file_path, line, line) for _ in range(draw(st.integers(0, 2)))
        ),
        doc_quality=draw(st.sampled_from(list(DocQualityKind))),
    )
    artifact = Artifact(
        ast_hash=fn.ast_hash,
        language=_FILES[file_path],
        kind=ArtifactKind.FUNCTION,
        name=fn.name,
        enclosing_scope=None,
        source_range=fn.source_range,
    )
    rows = [
        (artifact, _value("cognitive_complexity", draw(st.integers(0, 60)))),
        (artifact, _value("npath", draw(st.integers(1, 1000)))),
    ]
    return fn, rows


@st.composite
def _scan(draw: st.DrawFn) -> tuple[list[ParseResult], list[Row]]:
    """Draw parse results and metric rows for the files in :data:`_FILES`."""
    results: list[ParseResult] = []
    rows: list[Row] = []
    for file_path, language in _FILES.items():
        lines = draw(st.lists(st.integers(1, 500), unique=True, max_size=6))
        functions: list[FunctionDefNode] = []
        for line in lines:
            fn, fn_rows = draw(_function(file_path, line))
            functions.append(fn)
            rows.extend(fn_rows)
        classes = tuple(
            ClassDefNode(
                name=f"K{i}",
                source_range=SourceRange(file_path=file_path, line_start=1000 + i, line_end=1100),
                ast_hash=f"k{i}",
                method_qualified_names=tuple(f"K{i}.m{j}" for j in range(draw(st.integers(0, 3)))),
                doc_quality=draw(st.sampled_from(list(DocQualityKind))),
            )
            for i in range(draw(st.integers(0, 2)))
        )
        module = Artifact(
            ast_hash=f"mod-{file_path}",
            language=language,
            kind=ArtifactKind.MODULE,
            name=file_path,
            enclosing_scope=None,
            source_range=SourceRange(file_path=file_path, line_start=1, line_end=1200),
        )
        rows.append((module, _value("trivial_delegation_ratio", draw(st.floats(0, 1)))))
        rows.append((module, _value("function_length_bimodality", draw(st.floats(0, 1)))))
        results.append(
            ParseResult(
                file_path=file_path,
                language=language,
                functions=tuple(functions),
                classes=classes,
                call_sites=(),
            )
        )
    return results, rows


def _shuffled(report_inputs: tuple[list[ParseResult], list[Row]], seed: int) -> ZombieReport:
    """Compute the report after shuffling every input sequence by `seed`."""
    results, rows = report_inputs
    rng = random.Random(seed)
    results = [
        ParseResult(
            file_path=r.file_path,
            language=r.language,
            functions=tuple(rng.sample(r.functions, len(r.functions))),
            classes=tuple(rng.sample(r.classes, len(r.classes))),
            call_sites=(),
        )
        for r in results
    ]
    return compute(rng.sample(results, len(results)), rng.sample(rows, len(rows)))


@settings(max_examples=200, deadline=None)
@given(_scan())
def test_index_is_a_whole_number_from_0_to_100(scan: tuple[list[ParseResult], list[Row]]) -> None:
    """The index is an ``int`` from 0 to 100, or ``None`` when no function was scored."""
    report = compute(*scan)
    if report.functions_scored == 0:
        assert report.zombie_index is None
        return
    assert isinstance(report.zombie_index, int)
    assert 0 <= report.zombie_index <= 100


@settings(max_examples=100, deadline=None)
@given(_scan(), st.integers(0, 2**32))
def test_shuffled_inputs_give_an_equal_report(
    scan: tuple[list[ParseResult], list[Row]], seed: int
) -> None:
    """Shuffling the inputs leaves the report equal."""
    assert _shuffled(scan, seed) == compute(*scan)
