"""Maximum Nesting Depth metric (arch §1.4).

Walks the ControlFlowNode tree counting deepest nesting of block-level
control structures only. Expression-level CFNs (TERNARY,
BOOLEAN_SEQUENCE, COMPREHENSION) don't contribute — they're inline,
don't change indentation, aren't what §1.4 targets.
Serves FR-7 and FR-8.
"""

from __future__ import annotations

from savviety_instinct.analyze.metrics._resolve import resolve_function_node
from savviety_instinct.core.types import (
    AnalysisContext,
    Artifact,
    ArtifactKind,
    Confidence,
    InputKind,
    MetricValue,
)
from savviety_instinct.parse.types import ControlFlowNode, ControlFlowNodeKind

_BLOCK_KINDS: frozenset[ControlFlowNodeKind] = frozenset(
    {
        ControlFlowNodeKind.IF,
        ControlFlowNodeKind.ELIF,
        ControlFlowNodeKind.ELSE,
        ControlFlowNodeKind.FOR,
        ControlFlowNodeKind.WHILE,
        ControlFlowNodeKind.TRY,
        ControlFlowNodeKind.EXCEPT,
    }
)


def _max_depth(nodes: tuple[ControlFlowNode, ...]) -> int:
    """Return the deepest block-level nesting reached in `nodes`.

    The walk keeps its own stack of ``(node, depth of its parent)`` pairs
    and does not recurse. A recursive walk spends one Python stack frame
    per nesting level, so the functions this metric exists to find, those
    nested several hundred levels deep, raised ``RecursionError`` and
    ``instinct zombie`` then reported the file as clean because it had no
    metric rows. A block-level node sits one level below its parent; an
    expression-level node adds no depth, and its children are still
    walked at the parent's depth. Serves PZA-FR-10.
    """
    best = 0
    stack = [(node, 0) for node in nodes]
    while stack:
        node, parent_depth = stack.pop()
        depth = parent_depth + (1 if node.kind in _BLOCK_KINDS else 0)
        best = max(best, depth)
        stack.extend((child, depth) for child in node.children)
    return best


class MaxNestingDepthMetric:
    """Function-scoped deepest block nesting.

    [inferred] Computed from the tree here rather than read from the
    cached ``ControlFlowNode.nesting_depth``, because that cache counts
    expression-level nodes the metric must skip. Serves FR-7.
    """

    id: str = "max_nesting_depth"
    version: str = "1.0.0"
    applies_to: frozenset[ArtifactKind] = frozenset({ArtifactKind.FUNCTION})
    required_inputs: frozenset[InputKind] = frozenset({InputKind.AST})
    shape_invariant: bool = True

    def compute(self, artifact: Artifact, context: AnalysisContext) -> MetricValue:
        """Return the deepest block-level nesting in the function body.

        Serves FR-7.
        """
        fn = resolve_function_node(self.id, artifact, context)
        return MetricValue(
            metric_id=self.id,
            value=_max_depth(fn.control_flow),
            metric_version=self.version,
            confidence=Confidence.HIGH,
        )


MAX_NESTING_DEPTH_METRIC = MaxNestingDepthMetric()
