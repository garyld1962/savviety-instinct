"""Inner regions: where inside a large Function the cognitive complexity sits."""

from __future__ import annotations

from savviety_instinct.core.types import (
    Artifact,
    ArtifactKind,
    Confidence,
    Language,
    MetricValue,
    SourceRange,
)
from savviety_instinct.parse.types import (
    ControlFlowNode,
    ControlFlowNodeKind,
    DocQualityKind,
    FunctionDefNode,
    ParseResult,
)
from savviety_instinct.report.regions import (
    INNER_MAX_DESCENTS,
    INNER_MIN_STATEMENTS,
    InnerRegion,
    find_regions,
    find_swallowed_regions,
)
from savviety_instinct.report.zombie import compute

IF = ControlFlowNodeKind.IF
FOR = ControlFlowNodeKind.FOR


def _node(
    kind: ControlFlowNodeKind, start: int, end: int, *children: ControlFlowNode
) -> ControlFlowNode:
    """Build a control-flow node over lines ``start``-``end`` with the given children."""
    return ControlFlowNode(kind, SourceRange("a.py", start, end), 0, children)


def _fn(*blocks: ControlFlowNode, statements: int = 60) -> FunctionDefNode:
    """Build a Function with the given top-level blocks."""
    return FunctionDefNode(
        name="f",
        qualified_name="f",
        enclosing_class=None,
        source_range=SourceRange("a.py", 1, 200),
        ast_hash="h",
        parameter_names=(),
        control_flow=blocks,
        statement_count=statements,
        doc_quality=DocQualityKind.REASONED,
    )


def test_region_descends_to_the_dominant_child() -> None:
    """A for-for-if block (6 of 7) narrows to its inner if (3 of 7); the lone if is under 25%."""
    heavy = _node(FOR, 30, 60, _node(FOR, 31, 59, _node(IF, 32, 40)))
    light = _node(IF, 10, 12)
    assert find_regions(_fn(light, heavy), Language.PYTHON) == (InnerRegion(32, 40, "if", 3, 42),)


def test_region_stays_when_its_children_share_the_complexity() -> None:
    """A for holding two equal ifs has no dominant child, so the for is the region."""
    block = _node(FOR, 10, 40, _node(IF, 11, 20), _node(IF, 21, 30))
    assert find_regions(_fn(block), Language.PYTHON) == (InnerRegion(10, 40, "for", 5, 100),)


def test_descent_stops_when_the_child_is_under_the_function_floor() -> None:
    """A child holding most of its block but under 25% of the Function is not chosen."""
    block = _node(FOR, 10, 40, _node(IF, 11, 20))  # 3 of 11, child holds 2 (18%)
    singles = [_node(IF, 100 + 10 * i, 105 + 10 * i) for i in range(8)]
    assert find_regions(_fn(block, *singles), Language.PYTHON) == (
        InnerRegion(10, 40, "for", 3, 27),
    )


def test_equal_blocks_list_in_line_order() -> None:
    """Two blocks with equal complexity are both listed, earlier line first."""
    later, earlier = _node(IF, 50, 55), _node(IF, 10, 15)
    regions = find_regions(_fn(later, earlier), Language.PYTHON)
    assert [(r.line_start, r.share_percent) for r in regions] == [(10, 50), (50, 50)]


def test_at_most_three_regions() -> None:
    """Four blocks at 25% each give three regions."""
    blocks = [_node(IF, 10 * i, 10 * i + 5) for i in range(1, 5)]
    assert [r.line_start for r in find_regions(_fn(*blocks), Language.PYTHON)] == [10, 20, 30]


def test_spread_complexity_has_no_region() -> None:
    """Five equal blocks hold 20% each, so there is no single place to point at."""
    blocks = [_node(IF, 10 * i, 10 * i + 5) for i in range(1, 6)]
    assert find_regions(_fn(*blocks), Language.PYTHON) == ()


def test_small_function_has_no_region() -> None:
    """A Function under the statement cutoff is read whole."""
    assert (
        find_regions(_fn(_node(IF, 5, 9), statements=INNER_MIN_STATEMENTS - 1), Language.PYTHON)
        == ()
    )


def test_function_without_complexity_has_no_region() -> None:
    """No control flow means a zero total, and no division by it."""
    assert find_regions(_fn(), Language.PYTHON) == ()


def test_very_deep_block_does_not_overflow_the_stack() -> None:
    """A block nested 5,000 levels deep is summed without recursion and capped in descent."""
    node = _node(IF, 5000, 5001)
    for depth in range(4999, 0, -1):
        node = _node(IF, depth, 6000, node)
    (region,) = find_regions(_fn(node), Language.PYTHON)
    assert region.line_start == 1 + INNER_MAX_DESCENTS
    assert region.share_percent >= 99


def test_hotspot_carries_regions_for_a_large_function_only() -> None:
    """A large hotspot gets ``inner``; a small one, and the ranking, are unaffected."""
    big = _fn(_node(FOR, 30, 60, _node(IF, 31, 40)), statements=60)
    small = FunctionDefNode(
        name="s",
        qualified_name="s",
        enclosing_class=None,
        source_range=SourceRange("a.py", 300, 310),
        ast_hash="hs",
        parameter_names=(),
        control_flow=(_node(IF, 301, 305),),
        statement_count=5,
        doc_quality=DocQualityKind.REASONED,
    )
    rows = []
    for fn, cognitive in ((big, 40), (small, 30)):
        artifact = Artifact(
            ast_hash=fn.ast_hash,
            language=Language.PYTHON,
            kind=ArtifactKind.FUNCTION,
            name=fn.name,
            enclosing_scope=None,
            source_range=fn.source_range,
        )
        for metric_id, value in (("cognitive_complexity", cognitive), ("npath", 1)):
            rows.append((artifact, MetricValue(metric_id, value, "1", Confidence.HIGH)))
    result = ParseResult(
        file_path="a.py",
        language=Language.PYTHON,
        functions=(big, small),
        classes=(),
        call_sites=(),
    )
    report = compute([result], rows)
    by_name = {h.qualname: h for h in report.hotspots}
    assert by_name["f"].inner == (InnerRegion(31, 40, "if", 2, 66),)
    assert by_name["s"].inner == ()


def _swallowing(statements: int, *handler_lines: tuple[int, int]) -> FunctionDefNode:
    """Build a Function with a silent handler on each of the given line spans."""
    return FunctionDefNode(
        name="f",
        qualified_name="f",
        enclosing_class=None,
        source_range=SourceRange("a.py", 1, 200),
        ast_hash="h",
        parameter_names=(),
        statement_count=statements,
        silent_handlers=tuple(SourceRange("a.py", start, end) for start, end in handler_lines),
        doc_quality=DocQualityKind.REASONED,
    )


def _hotspots(*functions: FunctionDefNode) -> dict[str, tuple[InnerRegion, ...]]:
    """Scan `functions` with no metric rows and return each hotspot's regions by name."""
    result = ParseResult(
        file_path="a.py",
        language=Language.PYTHON,
        functions=functions,
        classes=(),
        call_sites=(),
    )
    return {h.qualname: h.inner for h in compute([result], []).hotspots}


def test_swallowed_regions_list_each_handler_without_a_complexity() -> None:
    """A handler region has lines and the kind ``swallowed``, and no complexity or share."""
    assert find_swallowed_regions(_swallowing(5, (3, 4), (7, 8))) == (
        InnerRegion(3, 4, "swallowed", None, None),
        InnerRegion(7, 8, "swallowed", None, None),
    )


def test_at_most_three_swallowed_regions() -> None:
    """A fourth handler is not listed; the first three in source order are."""
    regions = find_swallowed_regions(_swallowing(40, (10, 11), (20, 21), (30, 31), (40, 41)))
    assert [r.line_start for r in regions] == [10, 20, 30]


def test_swallowed_hotspot_carries_its_handlers_even_when_small() -> None:
    """A small swallowed hotspot still gets its handler: the handler is the finding."""
    assert _hotspots(_swallowing(5, (7, 8))) == {"f": (InnerRegion(7, 8, "swallowed", None, None),)}


def test_handler_regions_follow_the_complexity_regions() -> None:
    """A large swallowed hotspot lists where its complexity sits, then its handlers."""
    fn = FunctionDefNode(
        name="f",
        qualified_name="f",
        enclosing_class=None,
        source_range=SourceRange("a.py", 1, 200),
        ast_hash="h",
        parameter_names=(),
        control_flow=(_node(FOR, 30, 60, _node(IF, 31, 40)),),
        statement_count=60,
        silent_handlers=(SourceRange("a.py", 12, 13),),
        doc_quality=DocQualityKind.REASONED,
    )
    assert _hotspots(fn) == {
        "f": (InnerRegion(31, 40, "if", 2, 66), InnerRegion(12, 13, "swallowed", None, None))
    }
