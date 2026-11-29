"""Tests for the TypeScript and TSX adapters. Serves PZA-FR-4, PZA-FR-5 and PZA-FR-6."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from savviety_instinct.core.types import Language
from savviety_instinct.parse.types import (
    ControlFlowNode,
    ControlFlowNodeKind,
    DelegationKind,
    ParseErrorKind,
    ParseResult,
)
from savviety_instinct.parse.typescript import TSX_ADAPTER, TYPESCRIPT_ADAPTER

FIXTURES = Path(__file__).parent / "fixtures" / "typescript"
K = ControlFlowNodeKind


def _ts(name: str) -> ParseResult:
    return TYPESCRIPT_ADAPTER.parse_path(FIXTURES / name)


def _kinds(nodes: tuple[ControlFlowNode, ...]) -> Counter[ControlFlowNodeKind]:
    counts: Counter[ControlFlowNodeKind] = Counter()
    for node in nodes:
        counts[node.kind] += 1
        counts.update(_kinds(node.children))
    return counts


def _fn_kinds(result: ParseResult, name: str) -> Counter[ControlFlowNodeKind]:
    fn = next(f for f in result.functions if f.name == name)
    return _kinds(fn.control_flow)


def test_both_adapters_report_typescript_language() -> None:
    assert TYPESCRIPT_ADAPTER.language is Language.TYPESCRIPT
    assert TSX_ADAPTER.language is Language.TYPESCRIPT
    assert _ts("forms.ts").language is Language.TYPESCRIPT


def test_each_named_function_form_yields_one_function() -> None:
    result = _ts("forms.ts")
    names = [f.qualified_name for f in result.functions]
    assert names == [
        "plain",
        "POST",
        "named",
        "gen",
        "Service.run",
        "Service.size[getter]",
        "Service.handler",
        "withCallback",
    ]
    assert result.ok


def test_anonymous_callback_yields_no_function_and_counts_toward_enclosing() -> None:
    result = _ts("forms.ts")
    assert "i" not in {f.name for f in result.functions}
    fn = next(f for f in result.functions if f.name == "withCallback")
    assert _kinds(fn.control_flow)[K.IF] == 1
    assert "i" in fn.identifier_names


def test_classes_and_abstract_classes_with_method_names() -> None:
    result = TSX_ADAPTER.parse_path(FIXTURES / "component.tsx")
    by_name = {c.name: c for c in result.classes}
    assert set(by_name) == {"Panel", "Shape"}
    assert by_name["Panel"].method_qualified_names == ("Panel.render",)
    # The abstract signature has no body, so only describe() is a method.
    assert by_name["Shape"].method_qualified_names == ("Shape.describe",)


def test_valid_tsx_yields_no_parse_error() -> None:
    result = TSX_ADAPTER.parse_path(FIXTURES / "component.tsx")
    assert result.ok
    assert "Counter" in {f.name for f in result.functions}


def test_if_else_if_else_mapping() -> None:
    assert _fn_kinds(_ts("flow.ts"), "branches") == Counter({K.IF: 1, K.ELIF: 1, K.ELSE: 1})


def test_loop_mapping_do_while_is_while() -> None:
    assert _fn_kinds(_ts("flow.ts"), "loops") == Counter({K.FOR: 2, K.WHILE: 2})


def test_catch_is_except() -> None:
    assert _fn_kinds(_ts("flow.ts"), "guarded") == Counter({K.TRY: 1, K.EXCEPT: 1})


def test_switch_is_match_and_each_arm_is_case() -> None:
    assert _fn_kinds(_ts("flow.ts"), "pick") == Counter({K.MATCH: 1, K.CASE: 3})


def test_ternary_and_boolean_sequences() -> None:
    counts = _fn_kinds(_ts("flow.ts"), "pickValue")
    assert counts[K.TERNARY] == 2
    # `(a ?? b ?? t) && (a || b)` is one sequence.
    assert counts[K.BOOLEAN_SEQUENCE] == 1


def test_delegation_kinds() -> None:
    result = _ts("delegation.ts")
    kinds = {f.name: f.delegation_kind for f in result.functions}
    assert kinds["passthrough"] is DelegationKind.RETURN_PASSTHROUGH
    assert kinds["assignDelegate"] is DelegationKind.ASSIGN_DELEGATE
    assert kinds["wrapper"] is DelegationKind.WRAPPER_NO_TRANSFORM
    assert kinds["arrowPass"] is DelegationKind.RETURN_PASSTHROUGH
    assert kinds["transform"] is DelegationKind.NONE
    assert kinds["inner"] is DelegationKind.NONE


def test_statement_count_and_call_sites() -> None:
    result = _ts("forms.ts")
    fn = next(f for f in result.functions if f.name == "POST")
    assert fn.statement_count == 2
    sites = [c for c in result.call_sites if c.callee_name == "fetchBody"]
    assert len(sites) == 1
    assert sites[0].enclosing_function == "POST"
    assert result.line_count > 1


def test_shape_hash_ignores_identifier_and_literal_renames() -> None:
    a = _ts("shapes_a.ts").functions[0]
    b = _ts("shapes_b.ts").functions[0]
    assert a.name != b.name
    assert a.ast_hash == b.ast_hash


def test_malformed_file_yields_syntax_error_with_partial_output() -> None:
    result = _ts("malformed.ts")
    assert not result.ok
    assert result.errors[0].kind is ParseErrorKind.SYNTAX
    assert "good" in {f.name for f in result.functions}


def test_unreadable_path_is_io_error(tmp_path: Path) -> None:
    result = TYPESCRIPT_ADAPTER.parse_path(tmp_path / "missing.ts")
    assert [e.kind for e in result.errors] == [ParseErrorKind.IO]
