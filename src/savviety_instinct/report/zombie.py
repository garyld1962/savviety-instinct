"""Zombie Index, sub-scores, severity bands and hotspots for one Ephemeral Scan.

The report is a pure function of parse results and metric rows: it reads
no clock, opens no file and never sees a tree-sitter node, so the same
inputs always give an equal report and the CLI owns every side effect.
Weights, ceilings and thresholds live here as named constants so the
index is calibrated in exactly one place.

Arithmetic runs on :class:`fractions.Fraction` rather than float. The
index rounds half up (``floor(x + 0.5)``), and a float sum such as
``12.5`` can land a hair below the half and round the wrong way; exact
fractions make the documented rounding the actual rounding. Only the
reported sub-score ``score`` is converted to float, after the index is
fixed. Serves PZA-FR-8 and PZA-FR-9.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction
from types import MappingProxyType
from typing import Final

from savviety_instinct import __version__
from savviety_instinct.core.types import (
    Artifact,
    ArtifactKind,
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
from savviety_instinct.report.regions import InnerRegion, find_regions, find_swallowed_regions

SUB_SCORE_NAMES: Final = (
    "swallowed_pulse",
    "cognitive_black_holes",
    "clone_sprawl",
    "undocumented_complexity",
    "ravioli_bimodal",
)
"""The five sub-scores, in the fixed order every report lists them."""

WEIGHTS: Final[Mapping[str, int]] = MappingProxyType(
    {
        "swallowed_pulse": 25,
        "cognitive_black_holes": 25,
        "clone_sprawl": 20,
        "undocumented_complexity": 15,
        "ravioli_bimodal": 15,
    }
)
"""Points each sub-score contributes at full strength; they total 100."""

CEILINGS: Final[Mapping[str, float]] = MappingProxyType(
    {
        "swallowed_pulse": 0.10,
        "cognitive_black_holes": 0.10,
        "clone_sprawl": 0.20,
        "undocumented_complexity": 1.00,
        "ravioli_bimodal": 0.50,
    }
)
"""Tripped share at which a sub-score reaches its full weight."""

COGNITIVE_THRESHOLD: Final = 25
"""A Function whose cognitive complexity is above this is a black hole."""

NPATH_THRESHOLD: Final = 200
"""A Function whose NPATH is above this is a black hole, if it also meets :data:`NPATH_MIN_COGNITIVE`."""

NPATH_MIN_COGNITIVE: Final = 15
"""Cognitive complexity an NPATH-only black hole must also reach.

The ``npath`` metric counts each ternary and each comprehension as 3 paths
and multiplies siblings, so five of them in a row give 243 and a short
function with no branching exceeds :data:`NPATH_THRESHOLD`. On requests,
click, httpx and Instinct itself, NPATH alone tripped most black holes
(10 of 16, 40 of 52, 16 of 17, 9 of 15). The floor is the same 15 as
:data:`UNDOCUMENTED_MIN_COGNITIVE`, the complexity at which a Function
must explain itself, and it removes 40 to 60% of those hits. The metric
itself is unchanged; only the trip rule reads it with a floor. Serves
PZA-FR-8. [inferred] Owner decision 2026-12-02, picked from floors of 8,
10, 15 and dropping NPATH.
"""

DELEGATION_THRESHOLD: Final = 0.40
"""A file whose trivial delegation ratio is above this is ravioli.

Delegation is the only trip rule of ``ravioli_bimodal``. The rule once
also tripped on ``function_length_bimodality`` above 0.555, but that
coefficient rises with skew as well as with a second mode, and function
lengths in ordinary code are skewed: most are short and a few are long.
On requests, click and httpx, 60 of the 62 files the sub-score tripped
did so on bimodality alone, among them 24 of the 27 files with 30 or more
Functions, and the ones read had a single mode. The metric is still
computed and reported by ``instinct run``; only this rule stopped reading
it. The sub-score keeps its name because the JSON report names it.
Serves PZA-FR-8. [inferred] Owner decision 2026-12-03.
"""

SWALLOWED_MIN_STATEMENTS: Final = 3
"""Statements a Function needs to be eligible for the swallowed pulse."""

CLONE_MIN_STATEMENTS: Final = 5
"""Statements a Function needs to be eligible for, or join, a clone group."""

UNDOCUMENTED_MIN_COGNITIVE: Final = 15
"""Cognitive complexity at which a Function must explain itself."""

UNDOCUMENTED_MIN_METHODS: Final = 2
"""Methods at which a Class must explain itself."""

_HINTS: Final[Mapping[str, str]] = MappingProxyType(
    {
        "swallowed": "Handle, re-raise or report the swallowed exception.",
        "black_hole": "Split it: its complexity or path count is beyond review.",
        "clone": "Merge the structural clones into one shared function.",
        "undocumented": "Document why it exists, not what its name already says.",
    }
)
"""Remediation hint per hotspot signal, in the order signals are listed."""

_NPATH_ONLY_HINT: Final = (
    "Check it: its path count is above 200, which a run of ternaries, boolean "
    "operators or comprehensions reaches without deep branching; split it if "
    "the paths are real."
)
"""Black-hole hint for a Function that trips on NPATH alone.

A Function with cognitive complexity from :data:`NPATH_MIN_COGNITIVE` up to
:data:`COGNITIVE_THRESHOLD` and NPATH above :data:`NPATH_THRESHOLD` is
listed, but "beyond review" would overstate it, so the hint says what was
measured and leaves the verdict to the reader. Serves PZA-FR-9.
"""

_UNEXPLAINED: Final = frozenset({DocQualityKind.MISSING, DocQualityKind.PARROT})
"""Doc qualities that trip the undocumented-complexity sub-score."""


class SeverityBand(StrEnum):
    """The named band a Zombie Index falls in.

    Bands give a reader a verdict without memorising the scale; their
    bounds are fixed by PZA-FR-8 and computed in :func:`band_for`.
    Serves PZA-FR-8.
    """

    #: Index below 20.
    HEALTHY = "HEALTHY"
    #: Index from 20 to 44.
    DRIFTING = "DRIFTING"
    #: Index from 45 to 69.
    INFECTED = "INFECTED"
    #: Index of 70 or more.
    CRITICAL = "CRITICAL"


@dataclass(frozen=True, slots=True)
class SubScore:
    """One weighted component of the Zombie Index.

    Counts are kept beside the score so a reader can see whether a high
    score rests on two Functions or two hundred. Serves PZA-FR-8.
    """

    name: str
    """One of :data:`SUB_SCORE_NAMES`."""
    weight: int
    """Points this sub-score adds at full strength."""
    eligible: int
    """Functions, Classes or files the sub-score's rule applies to."""
    tripped: int
    """Eligible items that broke the rule."""
    score: float
    """``min(1, share / ceiling)`` rounded to three decimals; 0 when nothing is eligible."""


@dataclass(frozen=True, slots=True)
class Hotspot:
    """One Function or Class worth fixing first, with why and how.

    A symbol appears at most once, carrying every signal it trips, so a
    reader sees one row per thing to fix rather than one per symptom.
    Serves PZA-FR-9.
    """

    file_path: str
    """The path as the parse result recorded it; the CLI makes it relative."""
    line: int
    """First line of the symbol."""
    qualname: str
    """Qualified name of a Function, or the name of a Class."""
    language: Language
    """Language of the file the symbol is in."""
    kind: ArtifactKind
    """``FUNCTION`` or ``CLASS``."""
    signals: tuple[str, ...]
    """Tripped signals, never empty, in the order of :data:`_HINTS`."""
    hint: str
    """Remediation advice, one sentence per signal."""
    inner: tuple[InnerRegion, ...] = ()
    """Where to look inside a Function: its complexity when large, then its swallowing handlers.

    Empty for a Class, and for a small Function that swallows nothing.
    """


@dataclass(frozen=True, slots=True)
class ZombieReport:
    """The result of one Ephemeral Scan.

    ``zombie_index`` and ``band`` are ``None`` rather than 0 when no
    Function was scored, because an empty scan is not evidence of
    health. Serves PZA-FR-8 and PZA-FR-9.
    """

    tool_version: str
    """Instinct version that produced the report."""
    scan_root: str
    """The scan argument as the user typed it."""
    languages: tuple[Language, ...]
    """Languages scanned, sorted by value."""
    zombie_index: int | None
    """Whole number from 0 to 100, or ``None`` when no Function was scored."""
    band: SeverityBand | None
    """Band of ``zombie_index``, or ``None`` with it."""
    sub_scores: tuple[SubScore, ...]
    """Exactly five, in :data:`SUB_SCORE_NAMES` order."""
    hotspots: tuple[Hotspot, ...]
    """Ranked hotspots, at most ``top`` of them."""
    files_scanned: int
    """Parse results given to :func:`compute`."""
    files_with_errors: int
    """Parse results that carried at least one parse error."""
    functions_scored: int
    """Functions across all parse results."""


def band_for(index: int) -> SeverityBand:
    """Return the band for a Zombie Index from 0 to 100.

    Serves PZA-FR-8.
    """
    if index < 20:
        return SeverityBand.HEALTHY
    if index < 45:
        return SeverityBand.DRIFTING
    if index < 70:
        return SeverityBand.INFECTED
    return SeverityBand.CRITICAL


def _strength(name: str, tripped: int, eligible: int) -> Fraction:
    """Return ``min(1, share / ceiling)`` exactly, or 0 when nothing is eligible.

    The ceiling goes through ``str`` so ``0.10`` becomes exactly 1/10
    rather than the binary float nearest to it.
    """
    if eligible == 0:
        return Fraction(0)
    return min(Fraction(1), Fraction(tripped, eligible) / Fraction(str(CEILINGS[name])))


def index_from_sub_scores(counts: Sequence[tuple[int, int]]) -> int:
    """Return the Zombie Index from ``(tripped, eligible)`` pairs in sub-score order.

    Computes ``floor(Σ weight × min(1, share / ceiling) + 0.5)`` in exact
    fractions, so a sum of exactly ``x.5`` always rounds up; Python's
    ``round`` would send it to the even neighbour. Serves PZA-FR-8.
    """
    total = sum(
        (
            WEIGHTS[name] * _strength(name, tripped, eligible)
            for name, (tripped, eligible) in zip(SUB_SCORE_NAMES, counts, strict=True)
        ),
        Fraction(0),
    )
    return math.floor(total + Fraction(1, 2))


def _numeric(value: MetricValue | None) -> int | float | None:
    """Return a metric's value as a number, or ``None`` when absent or categorical.

    The value is returned in the type the metric produced and is never
    converted to float. NPATH multiplies path counts, so one long
    Function can yield an integer beyond float range, and ``float`` of
    it raises ``OverflowError`` and would abort the whole scan. Python
    compares an integer of any size with an int or float threshold
    exactly, so the trip rules need no conversion. Serves PZA-FR-8.
    """
    if value is None or isinstance(value.value, str):
        return None
    return value.value


_FunctionKey = tuple[SourceRange, str, str | None]
"""A Function's source range, bare name and enclosing class."""


def _function_key(rng: SourceRange, name: str, scope: str | None) -> _FunctionKey:
    """Key that joins a Function to its metric rows.

    The stored-artifact pipeline names a Function by its bare name and
    enclosing class, so the key adds the source range to tell apart
    same-named Functions in one file. The range carries the start column,
    so same-named Functions on one line get separate rows too.
    """
    return (rng, name, scope)


def _index_metrics(
    metrics: Iterable[tuple[Artifact, MetricValue]],
) -> tuple[
    dict[_FunctionKey, dict[str, MetricValue]],
    dict[str, dict[str, MetricValue]],
]:
    """Split metric rows into per-Function and per-file lookups by metric id."""
    by_function: dict[_FunctionKey, dict[str, MetricValue]] = {}
    by_file: dict[str, dict[str, MetricValue]] = {}
    for artifact, value in metrics:
        rng = artifact.source_range
        if artifact.kind is ArtifactKind.MODULE:
            by_file.setdefault(rng.file_path, {})[value.metric_id] = value
        elif artifact.kind is ArtifactKind.FUNCTION:
            key = _function_key(rng, artifact.name, artifact.enclosing_scope)
            by_function.setdefault(key, {})[value.metric_id] = value
    return by_function, by_file


@dataclass(frozen=True, slots=True)
class _ScoredFunction:
    """A Function with its language, cognitive complexity and tripped signals."""

    fn: FunctionDefNode
    """The parsed Function."""
    language: Language
    """Language of its file."""
    cognitive: int | float
    """Cognitive complexity in the type the metric produced, 0 when it gave no value."""
    signals: tuple[str, ...]
    """Signals it trips, in :data:`_HINTS` order."""
    npath_only: bool = False
    """True when the black-hole signal tripped on NPATH and not on cognitive complexity."""


def _clone_hashes(results: Sequence[ParseResult]) -> frozenset[tuple[Language, str]]:
    """Return the ``(language, shape hash)`` pairs shared by two or more eligible Functions.

    Language is part of the key because equal hashes from two grammars
    describe different trees.
    """
    counts = Counter(
        (r.language, fn.ast_hash)
        for r in results
        for fn in r.functions
        if fn.statement_count >= CLONE_MIN_STATEMENTS
    )
    return frozenset(key for key, n in counts.items() if n >= 2)


def _score_function(
    fn: FunctionDefNode,
    language: Language,
    values: Mapping[str, MetricValue],
    clones: frozenset[tuple[Language, str]],
) -> _ScoredFunction:
    """Apply each Function trip rule from the PZA-FR-8 table to one Function.

    A missing metric value counts as not tripped, so a Function the
    metrics skipped never inflates the index.

    The black-hole rule trips on cognitive complexity above
    :data:`COGNITIVE_THRESHOLD`, or on NPATH above :data:`NPATH_THRESHOLD`
    when cognitive complexity is at least :data:`NPATH_MIN_COGNITIVE`, so a
    short function with several ternaries is not listed. A Function that
    trips on NPATH alone is marked ``npath_only`` so its hotspot hint does
    not claim it is beyond review.
    """
    cognitive = _numeric(values.get("cognitive_complexity"))
    npath = _numeric(values.get("npath"))
    over_cognitive = cognitive is not None and cognitive > COGNITIVE_THRESHOLD
    over_npath = (
        npath is not None
        and npath > NPATH_THRESHOLD
        and cognitive is not None
        and cognitive >= NPATH_MIN_COGNITIVE
    )
    tripped = {
        "swallowed": fn.statement_count >= SWALLOWED_MIN_STATEMENTS
        and fn.silent_exception_count >= 1,
        "black_hole": over_cognitive or over_npath,
        "clone": (language, fn.ast_hash) in clones,
        "undocumented": cognitive is not None
        and cognitive >= UNDOCUMENTED_MIN_COGNITIVE
        and fn.doc_quality in _UNEXPLAINED,
    }
    signals = tuple(s for s in _HINTS if tripped[s])
    return _ScoredFunction(
        fn, language, cognitive or 0, signals, npath_only=over_npath and not over_cognitive
    )


def _density(cognitive: int | float, statements: int) -> Fraction | float:
    """Return cognitive complexity per statement, the hotspot tie-break within a signal count.

    Ranking by raw cognitive complexity mostly lists the largest Functions,
    which the size check (PZA-FR-14) measures. Dividing by statements
    favours short, tangled Functions over long ones of the same signal
    count. Cognitive complexity may be an integer beyond float range (see
    :func:`_numeric`), so an integer is divided exactly with
    :class:`~fractions.Fraction`; a float stays a float. A Function with no
    statements counts as one. Serves PZA-FR-9. [inferred] Measured on the
    pinned size-check repositories, this lowers the overlap on requests from
    8 to 6 (docs/size-check.md).
    """
    count = max(statements, 1)
    return Fraction(cognitive, count) if isinstance(cognitive, int) else cognitive / count


def _file_trips(values: Mapping[str, MetricValue]) -> bool:
    """True when a file's trivial delegation ratio is above :data:`DELEGATION_THRESHOLD`."""
    delegation = _numeric(values.get("trivial_delegation_ratio"))
    return delegation is not None and delegation > DELEGATION_THRESHOLD


def _hotspot(
    file_path: str,
    line: int,
    qualname: str,
    language: Language,
    kind: ArtifactKind,
    signals: tuple[str, ...],
    *,
    npath_only: bool = False,
    inner: tuple[InnerRegion, ...] = (),
) -> Hotspot:
    """Build a Hotspot whose hint has one sentence per signal.

    `npath_only` swaps the black-hole sentence for
    :data:`_NPATH_ONLY_HINT`, so the hint never says a Function is beyond
    review on a path count alone.
    """
    hint = " ".join(
        _NPATH_ONLY_HINT if npath_only and s == "black_hole" else _HINTS[s] for s in signals
    )
    return Hotspot(file_path, line, qualname, language, kind, signals, hint, inner)


def compute(
    parse_results: Iterable[ParseResult],
    metrics: Iterable[tuple[Artifact, MetricValue]],
    *,
    top: int = 10,
    scan_root: str = ".",
    languages: Iterable[Language] | None = None,
    tool_version: str = __version__,
) -> ZombieReport:
    """Score one Ephemeral Scan and rank its hotspots.

    ``metrics`` are the ``(Artifact, MetricValue)`` rows the analysis
    pipeline yields; they are joined to Functions by source range and
    name, and to files by path. Classes are read from ``parse_results``
    directly because the pipeline emits no CLASS artifacts. ``languages``
    defaults to those present in ``parse_results``.

    Every collection in the output is sorted on a total key, so shuffled
    inputs give an equal report. Hotspots rank by signal count, then
    cognitive complexity per statement (0 for a Class), then path, line,
    name and kind.
    Serves PZA-FR-8 and PZA-FR-9.
    """
    results = list(parse_results)
    by_function, by_file = _index_metrics(metrics)
    scored = _score_functions(results, by_function, _clone_hashes(results))
    classes = _eligible_classes(results)
    files = [r for r in results if r.functions]
    counts = _sub_score_counts(scored, classes, files, by_file)

    index = index_from_sub_scores(counts) if scored else None
    return ZombieReport(
        tool_version=tool_version,
        scan_root=scan_root,
        languages=_report_languages(results, languages),
        zombie_index=index,
        band=band_for(index) if index is not None else None,
        sub_scores=_sub_scores(counts),
        hotspots=_rank_hotspots(scored, classes, top),
        files_scanned=len(results),
        files_with_errors=sum(1 for r in results if r.errors),
        functions_scored=len(scored),
    )


def _score_functions(
    results: Sequence[ParseResult],
    by_function: Mapping[_FunctionKey, Mapping[str, MetricValue]],
    clones: frozenset[tuple[Language, str]],
) -> list[_ScoredFunction]:
    """Score every Function in `results` against its own metric rows.

    A Function with no rows gets an empty mapping, which
    :func:`_score_function` reads as nothing tripped.
    """
    scored: list[_ScoredFunction] = []
    for r in results:
        for fn in r.functions:
            key = _function_key(fn.source_range, fn.name, fn.enclosing_class)
            scored.append(_score_function(fn, r.language, by_function.get(key, {}), clones))
    return scored


def _eligible_classes(results: Sequence[ParseResult]) -> list[tuple[ParseResult, ClassDefNode]]:
    """Return each Class with enough methods to owe a doc, beside its parse result.

    The parse result rides along because a Hotspot needs the Class's language.
    """
    return [
        (r, c)
        for r in results
        for c in r.classes
        if len(c.method_qualified_names) >= UNDOCUMENTED_MIN_METHODS
    ]


def _report_languages(
    results: Sequence[ParseResult], languages: Iterable[Language] | None
) -> tuple[Language, ...]:
    """Return `languages`, or those present in `results` when it is None, sorted by value.

    Sorting makes the report's language list independent of input order.
    """
    present = languages if languages is not None else (r.language for r in results)
    return tuple(sorted(set(present), key=lambda lang: lang.value))


def _sub_scores(counts: Sequence[tuple[int, int]]) -> tuple[SubScore, ...]:
    """Build the five SubScore rows from ``(tripped, eligible)`` pairs in sub-score order."""
    return tuple(
        SubScore(
            name=name,
            weight=WEIGHTS[name],
            eligible=eligible,
            tripped=tripped,
            score=round(float(_strength(name, tripped, eligible)), 3),
        )
        for name, (tripped, eligible) in zip(SUB_SCORE_NAMES, counts, strict=True)
    )


def _count[T](items: Iterable[T], keep: Callable[[T], bool]) -> int:
    """Return how many of `items` satisfy `keep`.

    One counting helper keeps :func:`_sub_score_counts` a table of rules
    instead of a run of separate filtered sums.
    """
    return sum(1 for item in items if keep(item))


def _sub_score_counts(
    scored: Sequence[_ScoredFunction],
    classes: Sequence[tuple[ParseResult, ClassDefNode]],
    files: Sequence[ParseResult],
    by_file: Mapping[str, Mapping[str, MetricValue]],
) -> list[tuple[int, int]]:
    """Return ``(tripped, eligible)`` for each sub-score, in :data:`SUB_SCORE_NAMES` order.

    `classes` holds only Classes with enough methods to be eligible, and
    `files` only files with at least one Function, so each pair here is
    a plain count of what the PZA-FR-8 table says to count. A Function
    lists each signal at most once, so a tally of signals is a count of
    Functions.
    """
    signals = Counter(signal for s in scored for signal in s.signals)
    return [
        (
            signals["swallowed"],
            _count(scored, lambda s: s.fn.statement_count >= SWALLOWED_MIN_STATEMENTS),
        ),
        (signals["black_hole"], len(scored)),
        (
            signals["clone"],
            _count(scored, lambda s: s.fn.statement_count >= CLONE_MIN_STATEMENTS),
        ),
        (
            signals["undocumented"]
            + _count(classes, lambda pair: pair[1].doc_quality in _UNEXPLAINED),
            _count(scored, lambda s: s.cognitive >= UNDOCUMENTED_MIN_COGNITIVE) + len(classes),
        ),
        (_count(files, lambda r: _file_trips(by_file.get(r.file_path, {}))), len(files)),
    ]


def _rank_hotspots(
    scored: Sequence[_ScoredFunction],
    classes: Sequence[tuple[ParseResult, ClassDefNode]],
    top: int,
) -> tuple[Hotspot, ...]:
    """Return the first `top` hotspots on the total ranking key :func:`compute` documents.

    Each candidate is paired with its cognitive density (0 for a Class)
    only for the sort, so a Hotspot carries no ranking-only field.
    """
    ranked: list[tuple[Fraction | float, Hotspot]] = [
        (
            _density(s.cognitive, s.fn.statement_count),
            _hotspot(
                s.fn.source_range.file_path,
                s.fn.source_range.line_start,
                s.fn.qualified_name,
                s.language,
                ArtifactKind.FUNCTION,
                s.signals,
                npath_only=s.npath_only,
                inner=find_regions(s.fn, s.language)
                + (find_swallowed_regions(s.fn) if "swallowed" in s.signals else ()),
            ),
        )
        for s in scored
        if s.signals
    ]
    ranked += [
        (
            0.0,
            _hotspot(
                c.source_range.file_path,
                c.source_range.line_start,
                c.name,
                r.language,
                ArtifactKind.CLASS,
                ("undocumented",),
            ),
        )
        for r, c in classes
        if c.doc_quality in _UNEXPLAINED
    ]
    ranked.sort(
        key=lambda pair: (
            -len(pair[1].signals),
            -pair[0],
            pair[1].file_path,
            pair[1].line,
            pair[1].qualname,
            pair[1].kind.value,
        )
    )
    return tuple(h for _, h in ranked[: max(top, 0)])
