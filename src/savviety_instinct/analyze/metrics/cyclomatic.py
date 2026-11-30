"""Cyclomatic Complexity (McCabe) metric.

Arch §1.1. Formula: M = decisions + 1.
Decisions count: if, elif, for, while, except, ternary, boolean sequence
(per group for Slice 3 — approximation), comprehension (per comprehension
for Slice 3 — approximation).

Confidence: high on plain Python with the standard decision set.

KNOWN GAP (metric_version=1.0.0):
- BOOLEAN_SEQUENCE counts +1 per group, NOT per operator. Arch §1.1 requires
  +1 per boolean operator (each `and`/`or`). Slice 3 ControlFlowNode does not
  carry operator count; adding it is a coordinated parse-layer bump.
- COMPREHENSION counts +1 per comprehension, NOT per generator/if clause.
  Same rationale.

Both gaps are documented in arch §1.1 pitfalls and tolerable because
cyclomatic is de-emphasized in favor of cognitive_complexity per §1.1 notes.
Fix in a later metric_version bump with finer-grained ControlFlowNode fields.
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

# Kinds that contribute to the decision count.
_DECISION_KINDS: frozenset[ControlFlowNodeKind] = frozenset(
    {
        ControlFlowNodeKind.IF,
        ControlFlowNodeKind.ELIF,
        ControlFlowNodeKind.FOR,
        ControlFlowNodeKind.WHILE,
        ControlFlowNodeKind.EXCEPT,
        ControlFlowNodeKind.CASE,  # 1.1.0: each match case arm is a decision (Bug B1 fix)
        ControlFlowNodeKind.TERNARY,
        ControlFlowNodeKind.BOOLEAN_SEQUENCE,  # +1 per group — see module docstring
        ControlFlowNodeKind.COMPREHENSION,  # +1 per comprehension — see module docstring
    }
)


def _count_decisions(nodes: tuple[ControlFlowNode, ...]) -> int:
    """Count the decision nodes in `nodes` and everything nested under them.

    The walk keeps its own stack and does not recurse. A recursive walk
    spends one Python stack frame per nesting level, so a function nested
    several hundred levels deep raised ``RecursionError`` and
    ``instinct zombie`` then reported the file as clean because it had no
    metric rows. A count does not depend on visiting order, so the stack
    order is free. Serves PZA-FR-10.
    """
    count = 0
    stack = list(nodes)
    while stack:
        node = stack.pop()
        if node.kind in _DECISION_KINDS:
            count += 1
        stack.extend(node.children)
    return count


class CyclomaticMetric:
    """Function-scoped McCabe complexity.

    [inferred] Kept alongside cognitive complexity because it is the familiar
    baseline reviewers compare against, even though it ranks lower.
    Shape-invariant, like every control-flow metric. Serves FR-7 and FR-8.
    """

    id: str = "cyclomatic_complexity"
    version: str = "1.2.0"
    applies_to: frozenset[ArtifactKind] = frozenset({ArtifactKind.FUNCTION})
    required_inputs: frozenset[InputKind] = frozenset({InputKind.AST})
    shape_invariant: bool = True

    def compute(self, artifact: Artifact, context: AnalysisContext) -> MetricValue:
        """Count decision nodes in the control-flow tree and add one.

        Serves FR-7.
        """
        fn = resolve_function_node(self.id, artifact, context)
        value = _count_decisions(fn.control_flow) + 1
        return MetricValue(
            metric_id=self.id,
            value=value,
            metric_version=self.version,
            confidence=Confidence.HIGH,
        )


CYCLOMATIC_METRIC = CyclomaticMetric()
