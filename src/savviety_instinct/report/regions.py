"""Inner regions: where inside a large Function its cognitive complexity sits.

A hotspot that is a long Function says only that the whole Function is
complex, which a reader can mistake for "it is big". A region points at the
top-level control-flow blocks that hold most of the complexity, with line
ranges, so the reader sees where to look. A region only locates a problem:
it has no hint, and it never becomes a hotspot or changes the ranking, the
index or the size check. Serves PZA-FR-9. [inferred] The cutoffs below are
a first guess, not calibrated.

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
from savviety_instinct.analyze.rules import load_cognitive_rules
from savviety_instinct.core.types import Language
from savviety_instinct.parse.types import ControlFlowNode, FunctionDefNode

INNER_MIN_STATEMENTS: Final = 25
"""A Function needs at least this many statements to get regions; smaller ones read whole."""

INNER_MIN_SHARE_PERCENT: Final = 25
"""A block must hold at least this share of the Function's cognitive complexity."""

INNER_MAX_REGIONS: Final = 3
"""At most this many regions are listed per Function."""


@dataclass(frozen=True, slots=True)
class InnerRegion:
    """One top-level block of a large Function and its share of the complexity.

    Descriptive only: there is no hint, because the tool can say where the
    complexity is but not always how to fix it. Serves PZA-FR-9.
    """

    line_start: int
    """First line of the block, 1-based."""
    line_end: int
    """Last line of the block, inclusive."""
    kind: str
    """The control-flow kind of the block, such as ``try`` or ``for``."""
    cognitive: int
    """Cognitive complexity of the block and everything inside it."""
    share_percent: int
    """The block's share of the Function's total, rounded down to a whole percent."""


def _block_shares(fn: FunctionDefNode, language: Language) -> list[tuple[ControlFlowNode, int]]:
    """Return each top-level block of ``fn`` with its cognitive complexity.

    Kept apart from :func:`find_regions` so each stays below the NPATH
    threshold the Zombie Index scores Instinct's own source against.
    Serves PZA-FR-9.
    """
    rules = load_cognitive_rules(language)
    return [(node, _compute((node,), rules)) for node in fn.control_flow]


def find_regions(fn: FunctionDefNode, language: Language) -> tuple[InnerRegion, ...]:
    """Return the blocks of ``fn`` that hold most of its cognitive complexity.

    Empty for a Function below :data:`INNER_MIN_STATEMENTS`, one with no
    complexity, or one whose complexity is spread so thin that no block
    reaches :data:`INNER_MIN_SHARE_PERCENT`: such a Function has no single
    place to point at. Regions sort by complexity descending, then line,
    so the output is deterministic. Serves PZA-FR-9.
    """
    if fn.statement_count < INNER_MIN_STATEMENTS:
        return ()
    parts = _block_shares(fn, language)
    total = sum(value for _, value in parts)
    regions = [
        InnerRegion(
            node.source_range.line_start,
            node.source_range.line_end,
            node.kind.value,
            value,
            value * 100 // total,
        )
        for node, value in parts
        if value * 100 >= INNER_MIN_SHARE_PERCENT * total > 0
    ]
    regions.sort(key=lambda r: (-r.cognitive, r.line_start, r.line_end))
    return tuple(regions[:INNER_MAX_REGIONS])
