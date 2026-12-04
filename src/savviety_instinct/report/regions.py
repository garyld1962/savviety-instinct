"""Inner regions: where inside a hotspot Function the reader should look.

A hotspot that is a long Function says only that the whole Function is
complex, which a reader can mistake for "it is big". A region points at the
top-level control-flow blocks that hold most of the complexity, with line
ranges, so the reader sees where to look. A region only locates a problem:
it has no hint, and it never becomes a hotspot or changes the ranking, the
index or the size check. Serves PZA-FR-9. [inferred] The cutoffs below are
a first guess, not calibrated.

A Function that swallows errors also gets one region per swallowing
handler, whatever its size: there the handler is the finding, and the
parser already knows its lines.

Cognitive complexity is a sum over control-flow nodes in which each node
adds its rule increment plus the nesting carried down to it. A top-level
node starts at nesting 0, so its subtree sum is an exact share of the
Function's total and the shares add up to it. The finder reads only
``FunctionDefNode`` and ``ControlFlowNode`` (PZA-FR-5).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from savviety_instinct.analyze.metrics.cognitive import _compute
from savviety_instinct.analyze.rules import CognitiveRules, load_cognitive_rules
from savviety_instinct.core.types import Language
from savviety_instinct.parse.types import ControlFlowNode, FunctionDefNode

INNER_MIN_STATEMENTS: Final = 25
"""A Function needs at least this many statements to get regions; smaller ones read whole."""

INNER_MIN_SHARE_PERCENT: Final = 25
"""A block must hold at least this share of the Function's cognitive complexity."""

INNER_MAX_DESCENTS: Final = 20
"""Most levels a region may descend below its top-level block.

Each step re-sums a child's subtree, so an unbounded walk down a very deep
block costs time quadratic in its depth. Twenty levels is deeper than any
readable function; a block nested further is reported at its twentieth
level. [inferred]
"""

INNER_MAX_REGIONS: Final = 3
"""At most this many regions are listed per Function."""


@dataclass(frozen=True, slots=True)
class InnerRegion:
    """One block of a hotspot Function: a share of its complexity, or a swallowing handler.

    Descriptive only: there is no hint, because the tool can say where the
    complexity is but not always how to fix it. Serves PZA-FR-9.
    """

    line_start: int
    """First line of the block, 1-based."""
    line_end: int
    """Last line of the block, inclusive."""
    kind: str
    """The control-flow kind of the block, such as ``try`` or ``for``.

    ``swallowed`` marks a handler that swallows the error, after the signal
    it explains.
    """
    cognitive: int | None
    """Cognitive complexity of the block and everything inside it.

    ``None`` for a swallowing handler, which is listed for what it does,
    not for how complex it is.
    """
    share_percent: int | None
    """The block's share of the Function's total, rounded down to a whole percent.

    ``None`` for a swallowing handler.
    """


def _block_shares(fn: FunctionDefNode, language: Language) -> list[tuple[ControlFlowNode, int]]:
    """Return each top-level block of ``fn`` with its cognitive complexity.

    Kept apart from :func:`find_regions` so each stays below the NPATH
    threshold the Zombie Index scores Instinct's own source against.
    Serves PZA-FR-9.
    """
    rules = load_cognitive_rules(language)
    return [(node, _compute((node,), rules)) for node in fn.control_flow]


def _descend(
    node: ControlFlowNode, value: int, total: int, rules: CognitiveRules
) -> tuple[ControlFlowNode, int]:
    """Follow ``node`` into its dominant child while one exists.

    A child is dominant when it holds more than half of the block's
    complexity and at least :data:`INNER_MIN_SHARE_PERCENT` of the whole
    Function. The child's value is summed at the nesting it really has
    inside the block, so it is exact. The walk stops at a block whose
    complexity is spread over its children, which is the place to point at.
    Serves PZA-FR-9.
    """
    nesting = 0
    for _ in range(INNER_MAX_DESCENTS):
        if rules.increments[node.kind].increments_nesting:
            nesting += 1
        for child in node.children:
            share = _compute((child,), rules, nesting)
            if share * 2 > value and share * 100 >= INNER_MIN_SHARE_PERCENT * total:
                node, value = child, share
                break
        else:
            break
    return node, value


def find_regions(fn: FunctionDefNode, language: Language) -> tuple[InnerRegion, ...]:
    """Return the blocks of ``fn`` that hold most of its cognitive complexity.

    Each qualifying top-level block is narrowed to its dominant child, and
    that child's dominant child, as far as :func:`_descend` goes.

    Empty for a Function below :data:`INNER_MIN_STATEMENTS`, one with no
    complexity, or one whose complexity is spread so thin that no block
    reaches :data:`INNER_MIN_SHARE_PERCENT`: such a Function has no single
    place to point at. Regions sort by complexity descending, then line,
    so the output is deterministic. Serves PZA-FR-9.
    """
    if fn.statement_count < INNER_MIN_STATEMENTS:
        return ()
    rules = load_cognitive_rules(language)
    rules = load_cognitive_rules(language)
    parts = _block_shares(fn, language)
    total = sum(value for _, value in parts)
    picked = [
        _descend(node, value, total, rules)
        for node, value in parts
        if value != 0 and value * 100 >= INNER_MIN_SHARE_PERCENT * total
    ]
    picked.sort(key=lambda p: (-p[1], p[0].source_range.line_start, p[0].source_range.line_end))
    return tuple(
        InnerRegion(
            node.source_range.line_start,
            node.source_range.line_end,
            node.kind.value,
            value,
            value * 100 // total,
        )
        for node, value in picked[:INNER_MAX_REGIONS]
    )


SWALLOWED_KIND: Final = "swallowed"
"""The ``kind`` of a region that is a swallowing handler; the name of the signal it explains."""


def find_swallowed_regions(fn: FunctionDefNode) -> tuple[InnerRegion, ...]:
    """Return a region for each handler in ``fn`` that swallows the error.

    Unlike :func:`find_regions` there is no size cutoff: the swallowed
    signal trips on Functions of three statements, and the handler is the
    exact thing to fix, so its lines help in a short Function too. The
    first :data:`INNER_MAX_REGIONS` handlers in source order are listed,
    which keeps a Function full of them from flooding the table. The
    caller decides whether the signal tripped. Serves PZA-FR-9.
    [inferred]
    """
    return tuple(
        InnerRegion(r.line_start, r.line_end, SWALLOWED_KIND, None, None)
        for r in fn.silent_handlers[:INNER_MAX_REGIONS]
    )
