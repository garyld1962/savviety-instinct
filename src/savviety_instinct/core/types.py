"""Domain types for Instinct.

Arch spec §5.1. Pure data; no I/O, no DB, no network.
Must not import from any other internal module. ``parse`` and
``graph`` types are referenced only under ``TYPE_CHECKING`` so the
layering holds at runtime. Serves FR-7 and FR-8.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from savviety_instinct.graph.types import CallGraph
    from savviety_instinct.parse.types import ParseResult


class Language(StrEnum):
    """Languages the product targets, as stored in the ``language`` column.

    Members exist for every MVP language (docs/decisions/ADR-002-mvp-boundary.md)
    even where no adapter is registered yet, because ``language`` is
    part of the artifact cache key (arch §4.2) and the stored values
    must not change when an adapter lands. One member per language,
    not per grammar: TSX is a grammar of ``TYPESCRIPT``. Serves FR-1
    and FR-13.
    """

    PYTHON = "python"
    RUST = "rust"
    CSHARP = "csharp"
    TYPESCRIPT = "typescript"


class ArtifactKind(StrEnum):
    """Granularity a metric applies to: function, class or module (arch §5.1).

    [inferred] A closed enum rather than free text so a metric's
    ``applies_to`` set can be checked at registry load time.
    Serves FR-7.
    """

    FUNCTION = "function"
    CLASS = "class"
    MODULE = "module"


class Confidence(StrEnum):
    """How far a metric value can be trusted (arch §9).

    Values degrade to ``MEDIUM`` or ``LOW`` instead of being fabricated;
    ranking multiplies by a confidence factor of 1.0, 0.75 or 0.5.
    Serves NFR-20, NFR-21 and NFR-22.
    """

    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class InputKind(StrEnum):
    """Inputs a metric needs before it can run.

    [inferred] Declared per metric so the pipeline can skip a metric
    whose inputs (git history, call graph) are unavailable rather than
    let it compute from partial data. Serves NFR-20.
    """

    AST = "ast"
    CALL_GRAPH = "call_graph"
    MODULE_GRAPH = "module_graph"
    GIT_HISTORY = "git_history"
    IMPORTS = "imports"
    TYPES = "types"


@dataclass(frozen=True, slots=True)
class SourceRange:
    """File path and 1-based inclusive line span of an artifact.

    [inferred] Kept apart from ``Artifact.ast_hash`` because location is
    per-occurrence: the same shape can appear at many ranges and still
    dedupe to one stored artifact. Serves FR-13.

    ``col_start`` is the 0-based column of the first character. Lines alone
    are not an identity: two functions written on one line share a line
    span, and a lookup by lines gave both the first one's metrics (ordinary
    in TypeScript: accessor pairs, object-literal methods, minified code).
    It defaults to 0 so callers that only know lines keep working, and it
    is not persisted: stored locations keep file and lines only. Serves
    FR-13 and PZA-FR-5.
    """

    file_path: str
    line_start: int
    line_end: int
    #: 0-based column of the range's first character.
    col_start: int = 0


@dataclass(frozen=True, slots=True)
class Artifact:
    """One function, class or module, identified by AST shape (arch §5.1, §4.2).

    ``ast_hash`` with ``language`` and ``metric_version`` forms the MVP
    cache key (D6), so two shape-identical artifacts in different files
    share one stored row. Frozen so an artifact cannot change after it
    has been hashed. Serves FR-13.
    """

    ast_hash: str
    language: Language
    kind: ArtifactKind
    name: str
    enclosing_scope: str | None
    source_range: SourceRange


@dataclass(frozen=True, slots=True)
class MetricValue:
    """One computed value with its provenance (arch §5.1, §4.3).

    ``metric_version`` travels with every value so a changed number can
    be traced to a changed formula rather than changed code, and
    ``confidence`` lets reports de-emphasise weak values. Serves FR-8
    and NFR-21.
    """

    metric_id: str
    # Numeric for counts and ratios; str for categorical metrics like
    # stability_tier ("volatile" | "settled" | "dormant"). Do not narrow.
    value: float | int | str
    metric_version: str
    confidence: Confidence
    notes: str | None = None


@dataclass(frozen=True, slots=True)
class AnalysisContext:
    """Context passed to each Metric.compute().

    Slice 2 added `call_graph`. Slice 3 adds `parse_result` so metrics can
    look up their own function's ControlFlowNode / statement_count without
    a second tree walk. All fields are keyword-only with defaults; the
    absolute core → (parse|graph) layering rule is preserved via
    TYPE_CHECKING + string annotations (arch §2). Serves FR-7.
    """

    call_graph: "CallGraph | None" = None  # noqa: UP037 — quoted for explicit forward-ref
    parse_result: "ParseResult | None" = None  # noqa: UP037 — quoted for explicit forward-ref


@runtime_checkable
class Metric(Protocol):
    """Protocol every metric implements (arch §5.1).

    A Protocol rather than a base class keeps metrics pluggable without
    inheritance (arch §14 architecture rule 2). ``runtime_checkable`` lets
    tests assert conformance. Serves FR-7 and FR-8.
    """

    id: str
    version: str
    applies_to: frozenset[ArtifactKind]
    required_inputs: frozenset[InputKind]
    # True when the value is fully determined by the identifier/literal-blind
    # AST shape that ast_hash captures (arch §4.2). False for metrics that
    # read identifier text (e.g. identifier_quality, delegation classification):
    # their values are per-occurrence and MUST NOT be served from any cache or
    # store row keyed on ast_hash — shape-identical code can score differently.
    shape_invariant: bool

    def compute(self, artifact: Artifact, context: AnalysisContext) -> MetricValue:
        """Return this metric's value for `artifact`.

        [inferred] Implementations read only from `context`, never from disk,
        so the same artifact and context always give the same value.
        Serves FR-9.
        """
