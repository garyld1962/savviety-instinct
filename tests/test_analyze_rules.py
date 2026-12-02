"""Tests for analyze.rules — cognitive rules YAML loader."""

from __future__ import annotations

import pytest

from savviety_instinct.analyze.metrics.cognitive import _compute
from savviety_instinct.analyze.rules import CognitiveIncrement, load_cognitive_rules
from savviety_instinct.core.types import Language
from savviety_instinct.parse.adapter import get_adapter
from savviety_instinct.parse.types import ControlFlowNodeKind


def test_load_python_rules_succeeds() -> None:
    rules = load_cognitive_rules(Language.PYTHON)
    assert rules.language == Language.PYTHON


def test_rules_include_every_kind() -> None:
    rules = load_cognitive_rules(Language.PYTHON)
    for kind in ControlFlowNodeKind:
        assert kind in rules.increments, f"Missing rule for {kind}"


def test_if_rule_structure() -> None:
    rules = load_cognitive_rules(Language.PYTHON)
    if_rule = rules.increments[ControlFlowNodeKind.IF]
    assert isinstance(if_rule, CognitiveIncrement)
    assert if_rule.base == 1
    assert if_rule.increments_nesting is True


def test_else_does_not_nest() -> None:
    rules = load_cognitive_rules(Language.PYTHON)
    else_rule = rules.increments[ControlFlowNodeKind.ELSE]
    assert else_rule.base == 1
    assert else_rule.increments_nesting is False


def test_try_has_zero_base_but_nests() -> None:
    """try itself is +0 (wrapper) but nests its except clauses."""
    rules = load_cognitive_rules(Language.PYTHON)
    try_rule = rules.increments[ControlFlowNodeKind.TRY]
    assert try_rule.base == 0
    assert try_rule.increments_nesting is True


def test_load_is_cached() -> None:
    a = load_cognitive_rules(Language.PYTHON)
    b = load_cognitive_rules(Language.PYTHON)
    assert a is b  # same object returned from lru_cache


def test_typescript_rules_cover_every_kind() -> None:
    """The TypeScript rule table has an increment for every control-flow kind."""
    rules = load_cognitive_rules(Language.TYPESCRIPT)
    assert rules.language == Language.TYPESCRIPT
    assert set(rules.increments) == set(ControlFlowNodeKind)


def test_typescript_switch_catch_semantics() -> None:
    """Sonar: switch +1, case arms +0 but nesting, catch +1 nesting, try +0."""
    inc = load_cognitive_rules(Language.TYPESCRIPT).increments
    assert (
        inc[ControlFlowNodeKind.MATCH].base,
        inc[ControlFlowNodeKind.MATCH].increments_nesting,
    ) == (1, True)
    assert (
        inc[ControlFlowNodeKind.CASE].base,
        inc[ControlFlowNodeKind.CASE].increments_nesting,
    ) == (0, True)
    assert (
        inc[ControlFlowNodeKind.EXCEPT].base,
        inc[ControlFlowNodeKind.EXCEPT].increments_nesting,
    ) == (1, True)
    assert inc[ControlFlowNodeKind.TRY].base == 0


def test_typescript_switch_arm_body_pays_nesting_penalty() -> None:
    """A switch holding one nested ``if`` scores 3: +1 switch, +2 nested if.

    Pins the end-to-end value through the real adapter, because the rule
    table alone cannot show it: the adapter hangs arm bodies off CASE
    siblings, so the nesting level must come from the ``case`` rule.
    Serves PZA-FR-5.
    """
    source = b"""
function pick(kind: number, flag: boolean): string {
  switch (kind) {
    case 1:
      if (flag) {
        return "a";
      }
      return "b";
    default:
      return "c";
  }
}
"""
    result = get_adapter(".ts").parse_source(source, "pick.ts")
    (fn,) = result.functions
    assert _compute(fn.control_flow, load_cognitive_rules(Language.TYPESCRIPT)) == 3


def test_python_table_unchanged() -> None:
    """The Python table keeps its ``MATCH``, ``CASE`` and ``EXCEPT`` increments."""
    inc = load_cognitive_rules(Language.PYTHON).increments
    assert inc[ControlFlowNodeKind.MATCH].base == 0
    assert inc[ControlFlowNodeKind.CASE].base == 1
    assert inc[ControlFlowNodeKind.EXCEPT].increments_nesting is False


def test_load_unsupported_language_raises() -> None:
    with pytest.raises(ValueError, match="No cognitive rules YAML for"):
        load_cognitive_rules(Language.RUST)
