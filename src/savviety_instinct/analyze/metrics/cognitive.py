"""Cognitive Complexity (Campbell / Sonar) metric.

Arch §1.2. Walks the ControlFlowNode tree tracking cumulative nesting depth
and applies per-language increment rules loaded from YAML. The nesting
counter is advanced based on the rule's `increments_nesting` flag, NOT the
raw parse-level `ControlFlowNode.nesting_depth` — this keeps the parser
rule-agnostic. Serves FR-7 and FR-8.
"""

from __future__ import annotations

from savviety_instinct.analyze.metrics._resolve import resolve_function_node
from savviety_instinct.analyze.rules import CognitiveRules, load_cognitive_rules
from savviety_instinct.core.types import (
    AnalysisContext,
    Artifact,
    ArtifactKind,
    Confidence,
    InputKind,
    MetricValue,
)
from savviety_instinct.parse.types import ControlFlowNode


def _compute(nodes: tuple[ControlFlowNode, ...], rules: CognitiveRules, nesting: int = 0) -> int:
    """Sum the rule increments over `nodes` and everything nested under them.

    The walk keeps its own stack of ``(node, nesting)`` pairs and does not
    recurse. A recursive walk spends one Python stack frame per nesting
    level, so a function nested several hundred levels deep raised
    ``RecursionError`` and ``instinct zombie`` then reported the file as
    clean because it had no metric rows. Each node's increment depends
    only on its own rule and the nesting carried down to it, so the sum
    does not depend on visiting order. ``nesting`` is the depth the nodes
    start at: 0 for a Function's top-level nodes, more for nodes inside a
    block, so a sub-block's share of the total can be read exactly.
    Serves PZA-FR-10.
    """
    total = 0
    stack = [(node, nesting) for node in nodes]
    while stack:
        node, nesting = stack.pop()
        rule = rules.increments[node.kind]
        if rule.base > 0:
            total += rule.base + nesting
        child_nesting = nesting + (1 if rule.increments_nesting else 0)
        stack.extend((child, child_nesting) for child in node.children)
    return total


class CognitiveMetric:
    """Function-scoped cognitive complexity, the primary comprehension signal.

    Shape-invariant: the value depends only on the control-flow tree,
    which ``ast_hash`` captures, so stored values may be reused for a
    matching hash. Serves FR-7 and FR-8.
    """

    id: str = "cognitive_complexity"
    version: str = "1.2.0"
    applies_to: frozenset[ArtifactKind] = frozenset({ArtifactKind.FUNCTION})
    required_inputs: frozenset[InputKind] = frozenset({InputKind.AST})
    shape_invariant: bool = True

    def compute(self, artifact: Artifact, context: AnalysisContext) -> MetricValue:
        """Sum the rule increments over the function's control-flow tree.

        Rules are looked up by the parse result's language, so a new
        language needs a YAML table and no change here. Serves FR-7.
        """
        fn = resolve_function_node(self.id, artifact, context)
        # resolve_function_node already raises ValueError when parse_result is
        # None; the assert only narrows the Optional for mypy.
        assert context.parse_result is not None
        rules = load_cognitive_rules(context.parse_result.language)
        value = _compute(fn.control_flow, rules)
        return MetricValue(
            metric_id=self.id,
            value=value,
            metric_version=self.version,
            confidence=Confidence.HIGH,
        )


COGNITIVE_METRIC = CognitiveMetric()
