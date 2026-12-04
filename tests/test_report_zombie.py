"""Unit tests for the Zombie Index, sub-scores, bands and hotspots.

Every fixture is built in memory from ``ParseResult`` and metric rows, so
the tests pin the arithmetic of ``report/zombie.py`` without parsing
source. Serves PZA-FR-8 and PZA-FR-9.
"""

from __future__ import annotations

import pytest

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
    ParseError,
    ParseErrorKind,
    ParseResult,
)
from savviety_instinct.report import zombie
from savviety_instinct.report.zombie import (
    SeverityBand,
    SubScore,
    band_for,
    compute,
    index_from_sub_scores,
)

#: One metric row: the artifact and a metric value for it.
Row = tuple[Artifact, MetricValue]


def _fn(
    name: str,
    line: int,
    *,
    file_path: str = "a.py",
    statements: int = 1,
    silent: int = 0,
    doc: DocQualityKind = DocQualityKind.REASONED,
    ast_hash: str | None = None,
    enclosing_class: str | None = None,
) -> FunctionDefNode:
    """Build a Function at `line` of `file_path`, with a hash of its own unless one is given."""
    qualname = f"{enclosing_class}.{name}" if enclosing_class else name
    return FunctionDefNode(
        name=name,
        qualified_name=qualname,
        enclosing_class=enclosing_class,
        source_range=SourceRange(file_path=file_path, line_start=line, line_end=line + 1),
        ast_hash=ast_hash if ast_hash is not None else f"hash-{file_path}-{line}",
        parameter_names=(),
        statement_count=statements,
        silent_handlers=tuple(SourceRange(file_path, line, line) for _ in range(silent)),
        doc_quality=doc,
    )


def _cls(
    name: str,
    line: int,
    methods: int,
    *,
    file_path: str = "a.py",
    doc: DocQualityKind = DocQualityKind.REASONED,
) -> ClassDefNode:
    """Build a Class at `line` with `methods` method names."""
    return ClassDefNode(
        name=name,
        source_range=SourceRange(file_path=file_path, line_start=line, line_end=line + 10),
        ast_hash=f"cls-{name}",
        method_qualified_names=tuple(f"{name}.m{i}" for i in range(methods)),
        doc_quality=doc,
    )


def _result(
    file_path: str,
    functions: tuple[FunctionDefNode, ...] = (),
    classes: tuple[ClassDefNode, ...] = (),
    *,
    language: Language = Language.PYTHON,
) -> ParseResult:
    """Build an error-free parse result for `file_path`."""
    return ParseResult(
        file_path=file_path,
        language=language,
        functions=functions,
        classes=classes,
        call_sites=(),
    )


def _value(metric_id: str, value: float) -> MetricValue:
    """Build a high-confidence metric value."""
    return MetricValue(
        metric_id=metric_id, value=value, metric_version="1", confidence=Confidence.HIGH
    )


def _fn_rows(
    fn: FunctionDefNode,
    *,
    cognitive: int = 0,
    npath: int = 1,
    language: Language = Language.PYTHON,
) -> list[Row]:
    """Return the cognitive-complexity and NPath rows for `fn`."""
    artifact = Artifact(
        ast_hash=fn.ast_hash,
        language=language,
        kind=ArtifactKind.FUNCTION,
        name=fn.name,
        enclosing_scope=fn.enclosing_class,
        source_range=fn.source_range,
    )
    return [
        (artifact, _value("cognitive_complexity", cognitive)),
        (artifact, _value("npath", npath)),
    ]


def _module_rows(
    file_path: str,
    *,
    delegation: float = 0.0,
    bimodality: float = 0.0,
    language: Language = Language.PYTHON,
) -> list[Row]:
    """Return the delegation-ratio and bimodality rows for the module `file_path`."""
    artifact = Artifact(
        ast_hash=f"mod-{file_path}",
        language=language,
        kind=ArtifactKind.MODULE,
        name=file_path,
        enclosing_scope=None,
        source_range=SourceRange(file_path=file_path, line_start=1, line_end=100),
    )
    return [
        (artifact, _value("trivial_delegation_ratio", delegation)),
        (artifact, _value("function_length_bimodality", bimodality)),
    ]


def _sub(report: zombie.ZombieReport, name: str) -> SubScore:
    """Return the sub-score called `name` from `report`."""
    return next(s for s in report.sub_scores if s.name == name)


# --- constants ----------------------------------------------------------------


def test_constants_match_the_prd_table() -> None:
    """The weights, ceilings, thresholds and sub-score names hold their fixed values and order."""
    assert list(zombie.WEIGHTS) == list(zombie.SUB_SCORE_NAMES)
    assert list(zombie.WEIGHTS.values()) == [25, 25, 20, 15, 15]
    assert list(zombie.CEILINGS.values()) == [0.10, 0.10, 0.20, 1.00, 0.50]
    assert list(zombie.CEILINGS) == list(zombie.SUB_SCORE_NAMES)
    assert zombie.COGNITIVE_THRESHOLD == 25
    assert zombie.NPATH_THRESHOLD == 200
    assert zombie.NPATH_MIN_COGNITIVE == 15
    assert zombie.DELEGATION_THRESHOLD == 0.40
    assert zombie.SUB_SCORE_NAMES == (
        "swallowed_pulse",
        "cognitive_black_holes",
        "clone_sprawl",
        "undocumented_complexity",
        "ravioli_bimodal",
    )


def test_weights_total_100() -> None:
    """The five weights add up to 100."""
    assert sum(zombie.WEIGHTS.values()) == 100


@pytest.mark.parametrize(
    ("index", "band"),
    [
        (0, SeverityBand.HEALTHY),
        (19, SeverityBand.HEALTHY),
        (20, SeverityBand.DRIFTING),
        (44, SeverityBand.DRIFTING),
        (45, SeverityBand.INFECTED),
        (69, SeverityBand.INFECTED),
        (70, SeverityBand.CRITICAL),
        (100, SeverityBand.CRITICAL),
    ],
)
def test_band_boundaries(index: int, band: SeverityBand) -> None:
    """Each band starts and ends at its fixed index."""
    assert band_for(index) is band


def test_band_values() -> None:
    """The bands are the four names, in order of severity."""
    assert [b.value for b in SeverityBand] == ["HEALTHY", "DRIFTING", "INFECTED", "CRITICAL"]


# --- index arithmetic ---------------------------------------------------------


@pytest.mark.parametrize(
    ("counts", "expected"),
    [
        # all zero
        ([(0, 10)] * 5, 0),
        # all capped
        ([(10, 10)] * 5, 100),
        # swallowed share 5% of a 10% ceiling: 25 * 0.5 = 12.5 rounds up to 13
        ([(1, 20), (0, 1), (0, 1), (0, 1), (0, 1)], 13),
        # clone 1/50 = 2% of 20%: 20 * 0.1 = 2.0
        ([(0, 1), (0, 1), (1, 50), (0, 1), (0, 1)], 2),
        # undocumented 1/3 of 100%: 15 / 3 = 5.0; ravioli 1/4 of 50%: 15 * 0.5 = 7.5
        # total 12.5 rounds up to 13
        ([(0, 1), (0, 1), (0, 1), (1, 3), (1, 4)], 13),
        # undocumented 1/7 of 100%: 15/7 = 2.142.. rounds down to 2
        ([(0, 1), (0, 1), (0, 1), (1, 7), (0, 1)], 2),
        # cognitive 1/30 of 10%: 25 / 3 = 8.33.. rounds down to 8
        ([(0, 1), (1, 30), (0, 1), (0, 1), (0, 1)], 8),
        # nothing eligible contributes 0
        ([(0, 0)] * 5, 0),
    ],
)
def test_index_arithmetic(counts: list[tuple[int, int]], expected: int) -> None:
    """The index for the given tripped and eligible counts is the expected whole number."""
    assert index_from_sub_scores(counts) == expected


def test_index_rounds_half_up_not_to_even() -> None:
    """A weighted sum ending in .5 rounds up."""
    # 25 * (1/40 / 0.10) = 6.25; plus 15 * (1/8 / 0.5) = 3.75 → 10.0
    assert index_from_sub_scores([(1, 40), (0, 1), (0, 1), (0, 1), (1, 8)]) == 10
    # 25 * 0.1 = 2.5 must round to 3, where round() would give 2
    assert index_from_sub_scores([(1, 100), (0, 1), (0, 1), (0, 1), (0, 1)]) == 3


# --- sub-score eligibility and trip rules ---------------------------------------


def test_report_has_exactly_five_sub_scores_in_order() -> None:
    """A report lists the five sub-scores in the fixed order with their weights."""
    report = compute([_result("a.py", (_fn("f", 1),))], [])
    assert tuple(s.name for s in report.sub_scores) == zombie.SUB_SCORE_NAMES
    assert [s.weight for s in report.sub_scores] == [25, 25, 20, 15, 15]


def test_swallowed_pulse_eligibility_and_trip() -> None:
    """Functions of three or more statements are eligible, and one with a silent handler trips."""
    fns = (
        _fn("short_swallow", 1, statements=2, silent=1),  # not eligible
        _fn("eligible_swallow", 10, statements=3, silent=1),  # eligible, trips
        _fn("eligible_clean", 20, statements=4),  # eligible, clean
    )
    report = compute([_result("a.py", fns)], [])
    sub = _sub(report, "swallowed_pulse")
    assert (sub.eligible, sub.tripped) == (2, 1)
    assert sub.score == 1.0  # 50% share over a 10% ceiling caps at 1
    signals = {h.qualname: h.signals for h in report.hotspots}
    assert signals == {"eligible_swallow": ("swallowed",)}


def test_cognitive_black_holes_trip_on_either_threshold() -> None:
    """A function trips above either threshold and not at it."""
    fns = tuple(_fn(f"f{i}", i * 10 + 1) for i in range(6))
    rows = [
        *_fn_rows(fns[0], cognitive=25, npath=200),  # at thresholds, no trip
        *_fn_rows(fns[1], cognitive=26),  # trips on cognitive
        *_fn_rows(fns[2], cognitive=15, npath=201),  # trips on npath at the floor
        *_fn_rows(fns[3]),
        *_fn_rows(fns[4], cognitive=14, npath=10**6),  # npath alone, under the floor: no trip
        *_fn_rows(fns[5], cognitive=0, npath=243),  # a run of ternaries: no trip
    ]
    report = compute([_result("a.py", fns)], rows)
    sub = _sub(report, "cognitive_black_holes")
    assert (sub.eligible, sub.tripped) == (6, 2)
    assert {h.qualname for h in report.hotspots} == {"f1", "f2"}


def test_npath_beyond_float_range_trips_without_overflow() -> None:
    """Metric values too large for a float still trip the sub-score."""
    # 10**400 is above the largest float, so float() of it raises OverflowError.
    fn = _fn("endless", 1)
    rows = _fn_rows(fn, cognitive=10**400, npath=10**400)
    report = compute([_result("a.py", (fn,))], rows)
    assert _sub(report, "cognitive_black_holes").tripped == 1
    assert [h.qualname for h in report.hotspots] == ["endless"]


def test_missing_metric_values_do_not_trip() -> None:
    """A function and a file with no metric rows trip nothing."""
    report = compute([_result("a.py", (_fn("f", 1),))], [])
    assert _sub(report, "cognitive_black_holes").tripped == 0
    assert _sub(report, "ravioli_bimodal").tripped == 0
    assert _sub(report, "ravioli_bimodal").eligible == 1


def test_undocumented_complexity_covers_functions_and_classes() -> None:
    """A missing or parrot doc trips for eligible functions and classes alike."""
    fns = (
        _fn("simple_missing", 1, doc=DocQualityKind.MISSING),  # cognitive 14, not eligible
        _fn("complex_missing", 10, doc=DocQualityKind.MISSING),  # trips
        _fn("complex_parrot", 20, doc=DocQualityKind.PARROT),  # trips
        _fn("complex_reasoned", 30, doc=DocQualityKind.REASONED),  # eligible, clean
    )
    classes = (
        _cls("One", 100, 1, doc=DocQualityKind.MISSING),  # 1 method, not eligible
        _cls("Two", 200, 2, doc=DocQualityKind.PARROT),  # trips
        _cls("Three", 300, 3, doc=DocQualityKind.REASONED),  # eligible, clean
    )
    rows = [
        *_fn_rows(fns[0], cognitive=14),
        *_fn_rows(fns[1], cognitive=15),
        *_fn_rows(fns[2], cognitive=20),
        *_fn_rows(fns[3], cognitive=15),
    ]
    report = compute([_result("a.py", fns, classes)], rows)
    sub = _sub(report, "undocumented_complexity")
    assert (sub.eligible, sub.tripped) == (5, 3)
    assert sub.score == 0.6
    kinds = {h.qualname: h.kind for h in report.hotspots}
    assert kinds == {
        "complex_missing": ArtifactKind.FUNCTION,
        "complex_parrot": ArtifactKind.FUNCTION,
        "Two": ArtifactKind.CLASS,
    }


def test_ravioli_bimodal_is_per_file_with_functions() -> None:
    """A file with a function is eligible and trips above the delegation threshold only."""
    results = [
        _result("empty.py"),  # no functions, not eligible
        _result("deleg.py", (_fn("f", 1, file_path="deleg.py"),)),
        _result("bimodal.py", (_fn("f", 1, file_path="bimodal.py"),)),
        _result("at_threshold.py", (_fn("f", 1, file_path="at_threshold.py"),)),
    ]
    rows = [
        *_module_rows("empty.py", delegation=1.0, bimodality=1.0),
        *_module_rows("deleg.py", delegation=0.41),
        *_module_rows("bimodal.py", bimodality=1.0),  # bimodality no longer trips
        *_module_rows("at_threshold.py", delegation=0.40, bimodality=0.555),
    ]
    report = compute(results, rows)
    sub = _sub(report, "ravioli_bimodal")
    assert (sub.eligible, sub.tripped) == (3, 1)
    assert sub.score == 0.667  # 33.3% over a 50% ceiling
    assert report.hotspots == ()  # ravioli is not a hotspot signal


def test_sub_score_is_rounded_to_three_decimals() -> None:
    """A one-in-three share is reported as 0.333."""
    fns = (_fn("f", 1, doc=DocQualityKind.MISSING), _fn("g", 50), _fn("h", 60))
    rows = [r for fn in fns for r in _fn_rows(fn, cognitive=15)]
    report = compute([_result("a.py", fns)], rows)
    assert _sub(report, "undocumented_complexity").score == 0.333


def test_nothing_eligible_scores_zero() -> None:
    """A sub-score with nothing eligible is 0."""
    report = compute([_result("a.py", (_fn("f", 1, statements=1),))], [])
    for name in ("swallowed_pulse", "clone_sprawl", "undocumented_complexity"):
        sub = _sub(report, name)
        assert (sub.eligible, sub.tripped, sub.score) == (0, 0, 0.0)


def test_ceiling_caps_each_sub_score_at_one() -> None:
    """A share above the ceiling scores 1.0 and adds the full weight to the index."""
    fns = tuple(_fn(f"f{i}", i * 10 + 1, statements=3, silent=1) for i in range(3))
    report = compute([_result("a.py", fns)], [])
    sub = _sub(report, "swallowed_pulse")
    assert sub.score == 1.0
    assert report.zombie_index == 25


# --- clone groups -------------------------------------------------------------


def test_same_shape_five_statement_functions_form_one_group() -> None:
    """Two functions of five or more statements with one hash both trip as clones."""
    fns = (
        _fn("alpha", 1, statements=5, ast_hash="same"),
        _fn("beta", 20, statements=7, ast_hash="same"),
        _fn("gamma", 40, statements=5, ast_hash="other"),
    )
    report = compute([_result("a.py", fns)], [])
    sub = _sub(report, "clone_sprawl")
    assert (sub.eligible, sub.tripped) == (3, 2)
    assert {h.qualname for h in report.hotspots} == {"alpha", "beta"}
    assert all(h.signals == ("clone",) for h in report.hotspots)


def test_four_statement_pair_forms_no_group() -> None:
    """Two same-hash functions of four statements are not eligible and form no group."""
    fns = (
        _fn("alpha", 1, statements=4, ast_hash="same"),
        _fn("beta", 20, statements=4, ast_hash="same"),
    )
    report = compute([_result("a.py", fns)], [])
    sub = _sub(report, "clone_sprawl")
    assert (sub.eligible, sub.tripped) == (0, 0)
    assert report.hotspots == ()


def test_small_twin_does_not_complete_a_group() -> None:
    """A four-statement function does not make a clone of its five-statement twin."""
    fns = (
        _fn("alpha", 1, statements=5, ast_hash="same"),
        _fn("beta", 20, statements=4, ast_hash="same"),
    )
    report = compute([_result("a.py", fns)], [])
    assert _sub(report, "clone_sprawl").tripped == 0


def test_clone_groups_never_cross_languages() -> None:
    """A Python and a TypeScript function with one hash are not clones of each other."""
    py = _fn("alpha", 1, file_path="a.py", statements=6, ast_hash="same")
    ts = _fn("alpha", 1, file_path="a.ts", statements=6, ast_hash="same")
    report = compute(
        [
            _result("a.py", (py,)),
            _result("a.ts", (ts,), language=Language.TYPESCRIPT),
        ],
        [],
    )
    sub = _sub(report, "clone_sprawl")
    assert (sub.eligible, sub.tripped) == (2, 0)


# --- hotspots -----------------------------------------------------------------


def test_no_two_hotspots_share_a_symbol() -> None:
    """A symbol with four signals is one hotspot, ranked first."""
    fn = _fn(
        "everything",
        1,
        statements=6,
        silent=2,
        doc=DocQualityKind.MISSING,
        ast_hash="same",
    )
    twin = _fn("twin", 50, statements=6, ast_hash="same")
    report = compute([_result("a.py", (fn, twin))], _fn_rows(fn, cognitive=40, npath=500))
    symbols = [(h.file_path, h.line, h.qualname, h.kind) for h in report.hotspots]
    assert len(symbols) == len(set(symbols))
    top = report.hotspots[0]
    assert top.qualname == "everything"
    assert top.signals == ("swallowed", "black_hole", "clone", "undocumented")
    assert top.hint


def test_two_signal_symbol_outranks_one_signal_symbol_of_any_size() -> None:
    """A small symbol with two signals ranks above a huge one with one signal."""
    huge = _fn("huge", 1, statements=500)
    small = _fn("small", 900, statements=3, silent=1, doc=DocQualityKind.MISSING)
    rows = [*_fn_rows(huge, cognitive=900, npath=10**9), *_fn_rows(small, cognitive=15)]
    report = compute([_result("a.py", (huge, small))], rows)
    assert [h.qualname for h in report.hotspots] == ["small", "huge"]
    assert report.hotspots[0].signals == ("swallowed", "undocumented")


def test_ties_break_on_cognitive_then_path_line_and_name() -> None:
    """Hotspots with equal signal counts order by cognitive complexity per statement, then path, then line."""
    a = _fn("a", 30, file_path="b.py", statements=3, silent=1)
    b = _fn("b", 10, file_path="b.py", statements=3, silent=1)
    c = _fn("c", 99, file_path="a.py", statements=3, silent=1)
    d = _fn("d", 99, file_path="z.py", statements=3, silent=1)
    klass = _cls("K", 1, 2, file_path="a.py", doc=DocQualityKind.MISSING)
    rows = _fn_rows(d, cognitive=5)
    report = compute(
        [
            _result("a.py", (c,), (klass,)),
            _result("b.py", (a, b)),
            _result("z.py", (d,)),
        ],
        rows,
    )
    assert [h.qualname for h in report.hotspots] == ["d", "K", "c", "b", "a"]


def test_equal_signal_counts_rank_by_cognitive_per_statement() -> None:
    """A short tangled Function outranks a long one with higher raw cognitive complexity."""
    long_fn = _fn("long_fn", 1, statements=300)
    short_fn = _fn("short_fn", 400, statements=10)
    rows = [*_fn_rows(long_fn, cognitive=90), *_fn_rows(short_fn, cognitive=40)]
    report = compute([_result("a.py", (long_fn, short_fn))], rows)
    assert [h.qualname for h in report.hotspots] == ["short_fn", "long_fn"]


def test_hotspots_truncate_to_top() -> None:
    """``top=2`` keeps the first two hotspots."""
    fns = tuple(_fn(f"f{i}", i * 10 + 1, statements=3, silent=1) for i in range(5))
    report = compute([_result("a.py", fns)], [], top=2)
    assert [h.qualname for h in report.hotspots] == ["f0", "f1"]


def test_hotspot_fields() -> None:
    """A hotspot carries its path, line, qualified name, language, kind, signals and a hint."""
    fn = _fn("m", 7, file_path="pkg/mod.ts", statements=3, silent=1, enclosing_class="C")
    report = compute([_result("pkg/mod.ts", (fn,), language=Language.TYPESCRIPT)], [])
    (hotspot,) = report.hotspots
    assert hotspot.file_path == "pkg/mod.ts"
    assert hotspot.line == 7
    assert hotspot.qualname == "C.m"
    assert hotspot.language is Language.TYPESCRIPT
    assert hotspot.kind is ArtifactKind.FUNCTION
    assert hotspot.signals == ("swallowed",)
    assert "exception" in hotspot.hint


def test_black_hole_hint_does_not_call_an_npath_only_function_beyond_review() -> None:
    """A Function over the NPATH threshold alone is listed, with a hint that states the measure."""
    by_npath, by_cognitive, by_both = _fn("paths", 1), _fn("deep", 5), _fn("both", 9)
    rows = [
        *_fn_rows(by_npath, cognitive=16, npath=324),
        *_fn_rows(by_cognitive, cognitive=26, npath=10),
        *_fn_rows(by_both, cognitive=26, npath=324),
    ]
    report = compute([_result("a.py", (by_npath, by_cognitive, by_both))], rows)
    hints = {h.qualname: h.hint for h in report.hotspots}
    assert {h.signals for h in report.hotspots} == {("black_hole",)}
    assert hints["paths"] == zombie._NPATH_ONLY_HINT
    assert "beyond review" not in hints["paths"]
    assert hints["deep"] == hints["both"] == zombie._HINTS["black_hole"]


# --- report totals ------------------------------------------------------------


def test_empty_input_gives_no_index_and_no_hotspots() -> None:
    """With no input the index and band are ``None`` and all five sub-scores are 0."""
    report = compute([], [])
    assert report.zombie_index is None
    assert report.band is None
    assert report.hotspots == ()
    assert report.functions_scored == 0
    assert len(report.sub_scores) == 5
    assert all(s.score == 0.0 for s in report.sub_scores)


def test_classes_alone_give_no_index() -> None:
    """A scan with classes and no functions has no index and no band."""
    report = compute([_result("a.py", (), (_cls("K", 1, 3, doc=DocQualityKind.MISSING),))], [])
    assert report.zombie_index is None
    assert report.band is None


def test_report_totals_and_metadata() -> None:
    """The report carries the scan root, its totals, the languages and the tool version."""
    broken = ParseResult(
        file_path="b.py",
        language=Language.PYTHON,
        functions=(_fn("g", 1, file_path="b.py"),),
        classes=(),
        call_sites=(),
        errors=(ParseError(kind=ParseErrorKind.SYNTAX, message="bad", source_range=None),),
    )
    report = compute(
        [_result("a.ts", (_fn("f", 1, file_path="a.ts"),), language=Language.TYPESCRIPT), broken],
        [],
        scan_root="src",
    )
    assert report.scan_root == "src"
    assert report.files_scanned == 2
    assert report.files_with_errors == 1
    assert report.functions_scored == 2
    assert report.languages == (Language.PYTHON, Language.TYPESCRIPT)
    assert report.tool_version
    assert report.zombie_index == 0
    assert report.band is SeverityBand.HEALTHY


def test_explicit_languages_are_echoed_sorted() -> None:
    """Languages passed to ``compute`` come back in sorted order."""
    report = compute([], [], languages=[Language.TYPESCRIPT, Language.PYTHON])
    assert report.languages == (Language.PYTHON, Language.TYPESCRIPT)
