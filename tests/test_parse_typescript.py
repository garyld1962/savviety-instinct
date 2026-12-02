"""Tests for the TypeScript and TSX adapters. Serves PZA-FR-4, PZA-FR-5 and PZA-FR-6."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

import tree_sitter_python
import tree_sitter_typescript
from tree_sitter import Language as Grammar
from tree_sitter import Parser

from savviety_instinct.core.types import Language
from savviety_instinct.parse.hashing import sexp_text
from savviety_instinct.parse.python import PYTHON_ADAPTER
from savviety_instinct.parse.types import (
    ControlFlowNode,
    ControlFlowNodeKind,
    DelegationKind,
    ParseErrorKind,
    ParseResult,
)
from savviety_instinct.parse.typescript import TSX_ADAPTER, TYPESCRIPT_ADAPTER

#: The directory holding the TypeScript fixtures.
FIXTURES = Path(__file__).parent / "fixtures" / "typescript"
#: Short alias for :class:`ControlFlowNodeKind`.
K = ControlFlowNodeKind


def _ts(name: str) -> ParseResult:
    """Parse the fixture called `name` with the ``typescript`` adapter."""
    return TYPESCRIPT_ADAPTER.parse_path(FIXTURES / name)


def _kinds(nodes: tuple[ControlFlowNode, ...]) -> Counter[ControlFlowNodeKind]:
    """Count the control-flow nodes of each kind in `nodes` and all their children."""
    counts: Counter[ControlFlowNodeKind] = Counter()
    for node in nodes:
        counts[node.kind] += 1
        counts.update(_kinds(node.children))
    return counts


def _fn_kinds(result: ParseResult, name: str) -> Counter[ControlFlowNodeKind]:
    """Count the control-flow kinds in the Function called `name`."""
    fn = next(f for f in result.functions if f.name == name)
    return _kinds(fn.control_flow)


def test_both_adapters_report_typescript_language() -> None:
    """Both adapters, and a result parsed by one, report ``Language.TYPESCRIPT``."""
    assert TYPESCRIPT_ADAPTER.language is Language.TYPESCRIPT
    assert TSX_ADAPTER.language is Language.TYPESCRIPT
    assert _ts("forms.ts").language is Language.TYPESCRIPT


def test_each_named_function_form_yields_one_function() -> None:
    """``forms.ts`` yields one Function per named form, in source order, with no error."""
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
    """The callback is no Function; its ``if`` and identifier belong to ``withCallback``."""
    result = _ts("forms.ts")
    assert "i" not in {f.name for f in result.functions}
    fn = next(f for f in result.functions if f.name == "withCallback")
    assert _kinds(fn.control_flow)[K.IF] == 1
    assert "i" in fn.identifier_names


def test_module_level_call_callback_is_named_by_its_binding() -> None:
    """A callback passed to a call bound to a variable becomes a Function named for it (F-4)."""
    source = (
        "function memo<T>(fn: T): T { return fn; }\n"
        "export const task = memo(() => { try { JSON.parse('bad'); } catch {} });\n"
        "export const wrapped = memo(memo(function () { if (a) { b(); } }));\n"
        "const plain = compute(1, 2);\n"
    )
    result = TYPESCRIPT_ADAPTER.parse_source(source.encode(), "f.ts")
    by_name = {f.name: f for f in result.functions}
    assert set(by_name) == {"memo", "task", "wrapped"}
    assert by_name["task"].silent_exception_count == 1
    assert _kinds(by_name["wrapped"].control_flow)[K.IF] == 1


def test_classes_and_abstract_classes_with_method_names() -> None:
    """``component.tsx`` yields both classes with the qualified names of their methods."""
    result = TSX_ADAPTER.parse_path(FIXTURES / "component.tsx")
    by_name = {c.name: c for c in result.classes}
    assert set(by_name) == {"Panel", "Shape"}
    assert by_name["Panel"].method_qualified_names == ("Panel.render",)
    # The abstract signature has no body, so only describe() is a method.
    assert by_name["Shape"].method_qualified_names == ("Shape.describe",)


def test_valid_tsx_yields_no_parse_error() -> None:
    """``component.tsx`` parses without error and yields the ``Counter`` Function."""
    result = TSX_ADAPTER.parse_path(FIXTURES / "component.tsx")
    assert result.ok
    assert "Counter" in {f.name for f in result.functions}


def test_if_else_if_else_mapping() -> None:
    """``if`` / ``else if`` / ``else`` map to ``IF``, ``ELIF`` and ``ELSE``."""
    assert _fn_kinds(_ts("flow.ts"), "branches") == Counter({K.IF: 1, K.ELIF: 1, K.ELSE: 1})


def test_loop_mapping_do_while_is_while() -> None:
    """The two ``for`` loops map to ``FOR``; ``while`` and ``do…while`` both map to ``WHILE``."""
    assert _fn_kinds(_ts("flow.ts"), "loops") == Counter({K.FOR: 2, K.WHILE: 2})


def test_catch_is_except() -> None:
    """``try`` maps to ``TRY`` and ``catch`` to ``EXCEPT``."""
    assert _fn_kinds(_ts("flow.ts"), "guarded") == Counter({K.TRY: 1, K.EXCEPT: 1})


def test_finally_block_control_flow_is_walked_as_siblings_of_try() -> None:
    """An ``if`` inside ``finally`` is found, at the depth of the ``try``.

    ``finally`` has no control-flow kind of its own, so the only evidence
    that the adapter walks it is the control flow it contains.
    """
    fn = next(f for f in _ts("nesting.ts").functions if f.name == "finallyWithIf")
    assert _kinds(fn.control_flow) == Counter({K.TRY: 1, K.EXCEPT: 1, K.IF: 1})
    assert [(node.kind, node.nesting_depth) for node in fn.control_flow] == [
        (K.TRY, 0),
        (K.EXCEPT, 0),
        (K.IF, 0),
    ]


def test_deep_expression_does_not_exhaust_the_python_stack() -> None:
    """A 3,000-term sum parses to one Function with no control flow.

    tree-sitter nests ``a + a + ...`` one level per operator, three times
    Python's default recursion limit of 1,000, so a recursive control-flow
    walk raises ``RecursionError`` here. The trailing ``if`` proves the walk
    still reaches what follows the deep expression.

    The depth stays at 3,000 on purpose: hashing the signature makes
    tree-sitter print the tree with C recursion, and a much deeper tree can
    overflow the native stack and kill the whole pytest process instead of
    failing this one test.
    """
    terms = " + ".join(["a"] * 3_000)
    source = f"export function deep(a: number): number {{\n  const s = {terms};\n"
    source += "  if (s) {\n    return s;\n  }\n  return 0;\n}\n"
    result = TYPESCRIPT_ADAPTER.parse_source(source.encode(), "deep.ts")
    assert result.ok
    assert [f.name for f in result.functions] == ["deep"]
    assert _kinds(result.functions[0].control_flow) == Counter({K.IF: 1})


def test_python_deep_expression_does_not_exhaust_the_python_stack() -> None:
    """The Python adapter walks a 3,000-term sum without recursion too.

    This sits beside the TypeScript test because it guards the same
    failure: a recursive control-flow walk raises ``RecursionError`` on one
    deep expression and aborts a whole ``instinct zombie`` scan. The depth
    stays at 3,000 for the reason given there.

    The trailing chain proves the walk still reaches what follows the deep
    expression, and pins the sibling order the adapter documents: IF, the
    IF condition's boolean sequence, then ELIF and ELSE.
    """
    terms = " + ".join(["a"] * 3_000)
    source = f"def deep(a):\n    s = {terms}\n"
    source += "    if s and a:\n        return s\n    elif a:\n        return a\n"
    source += "    else:\n        return 0\n"
    result = PYTHON_ADAPTER.parse_source(source.encode(), "deep.py")
    assert result.ok
    assert [f.name for f in result.functions] == ["deep"]
    assert [node.kind for node in result.functions[0].control_flow] == [
        K.IF,
        K.BOOLEAN_SEQUENCE,
        K.ELIF,
        K.ELSE,
    ]


def test_long_else_if_chain_does_not_exhaust_the_python_stack() -> None:
    """A 1,200-arm ``else if`` chain yields one IF and 1,199 flat ELIF siblings.

    tree-sitter nests each ``else if`` inside the previous one, so a walk
    that recursed per arm would fail on generated dispatch code.

    The chain stays at 1,200 arms on purpose: that is past Python's default
    recursion limit of 1,000, which is what this test guards, while hashing
    the signature makes tree-sitter print the tree with C recursion, and a
    much longer chain can overflow a 2 MB native stack and kill the whole
    pytest process instead of failing this one test.
    """
    chain = "if (a === 0) {}" + "".join(f" else if (a === {i}) {{}}" for i in range(1, 1_200))
    source = f"export function chain(a: number): void {{\n  {chain}\n}}\n"
    result = TYPESCRIPT_ADAPTER.parse_source(source.encode(), "chain.ts")
    assert result.ok
    control_flow = result.functions[0].control_flow
    assert Counter(node.kind for node in control_flow) == Counter({K.IF: 1, K.ELIF: 1_199})


def _source_kinds(body: str) -> Counter[ControlFlowNodeKind]:
    """Parse `body` as the body of one function and count its control-flow kinds."""
    source = f"function f(a: number, b: number): void {{\n{body}\n}}\n"
    result = TYPESCRIPT_ADAPTER.parse_source(source.encode(), "f.ts")
    assert result.ok
    return _kinds(result.functions[0].control_flow)


def test_comment_before_else_block_keeps_the_branch_control_flow() -> None:
    """A comment between ``else`` and its block does not hide the block."""
    for comment in ("/* note */", "// note\n"):
        body = f"if (a) {{}} else {comment} {{ if (b) {{}} for (;;) {{}} }}"
        assert _source_kinds(body) == Counter({K.IF: 2, K.ELSE: 1, K.FOR: 1})


def test_comment_before_else_if_is_still_elif() -> None:
    """A comment between ``else`` and ``if`` leaves the chain flat, as without it."""
    for comment in ("/* note */", "// note\n"):
        body = f"if (a) {{}} else {comment} if (b) {{ while (a) {{}} }} else {{}}"
        assert _source_kinds(body) == Counter({K.IF: 1, K.ELIF: 1, K.WHILE: 1, K.ELSE: 1})
        assert _source_kinds(body) == _source_kinds(body.replace(comment, ""))


def test_wrapped_function_value_is_a_named_function() -> None:
    """Parentheses, casts and ``!`` around a function value keep it a Function."""
    forms = (
        "const f = (() => { if (a) {} });",
        "const f = (function () { if (a) {} });",
        "const f = (() => { if (a) {} }) as Handler;",
        "const f = (() => { if (a) {} }) satisfies Handler;",
        "const f = (() => { if (a) {} })!;",
        "const f = ((/* c */ (() => { if (a) {} }) as Handler)!);",
        "class C { f = (() => { if (a) {} }) as Handler; }",
    )
    for source in forms:
        result = TYPESCRIPT_ADAPTER.parse_source(source.encode(), "f.ts")
        assert result.ok, source
        assert [fn.name for fn in result.functions] == ["f"], source
        fn = result.functions[0]
        assert _kinds(fn.control_flow) == Counter({K.IF: 1}), source
        # The declarator, not the wrapped value, owns the range.
        assert fn.source_range.col_start == source.index("f = "), source


def test_wrapped_non_function_value_is_not_a_function() -> None:
    """A parenthesized, cast value that is not a function yields no Function."""
    result = TYPESCRIPT_ADAPTER.parse_source(b"const n = (1 + 2) as number;", "f.ts")
    assert result.ok and result.functions == ()


def test_switch_is_match_and_each_arm_is_case() -> None:
    """``switch`` maps to ``MATCH`` and each of its three arms to ``CASE``."""
    assert _fn_kinds(_ts("flow.ts"), "pick") == Counter({K.MATCH: 1, K.CASE: 3})


def test_ternary_and_boolean_sequences() -> None:
    """``pickValue`` has two ternaries and one boolean sequence."""
    counts = _fn_kinds(_ts("flow.ts"), "pickValue")
    assert counts[K.TERNARY] == 2
    # `(a ?? b ?? t) && (a || b)` is one sequence.
    assert counts[K.BOOLEAN_SEQUENCE] == 1


def test_control_flow_in_statement_headers_is_walked() -> None:
    """An ``if`` condition, a loop header and a ``switch`` value each yield their node.

    The bodies in ``headers`` hold no control flow, so the two boolean
    sequences and the ternary can only come from the header walks. Each is
    a sibling right after the statement that owns it, at that statement's
    depth, which is the layout the NPATH metric reads an ``if`` condition
    from. The order is pinned as well as the counts, because a header
    walked before its statement would keep the counts and break that
    layout. Serves PZA-FR-5.
    """
    fn = next(f for f in _ts("conditions.ts").functions if f.name == "headers")
    assert [(node.kind, node.nesting_depth) for node in fn.control_flow] == [
        (K.IF, 0),
        (K.BOOLEAN_SEQUENCE, 0),
        (K.WHILE, 0),
        (K.BOOLEAN_SEQUENCE, 0),
        (K.MATCH, 0),
        (K.TERNARY, 0),
        (K.CASE, 0),
        (K.CASE, 0),
    ]
    assert all(node.children == () for node in fn.control_flow)


def test_nullish_chain_alone_is_one_boolean_sequence() -> None:
    """``a ?? b ?? c`` with no ``&&`` or ``||`` yields exactly one BOOLEAN_SEQUENCE.

    The ``??`` in ``pickValue`` sits under an ``&&`` that forms the sequence
    by itself, so only a function whose sole boolean is ``??`` shows that
    the operator counts. Serves PZA-FR-5.
    """
    assert _fn_kinds(_ts("conditions.ts"), "nullish") == Counter({K.BOOLEAN_SEQUENCE: 1})


def test_delegation_kinds() -> None:
    """Each function in ``delegation.ts`` gets its expected delegation kind."""
    result = _ts("delegation.ts")
    kinds = {f.name: f.delegation_kind for f in result.functions}
    assert kinds["passthrough"] is DelegationKind.RETURN_PASSTHROUGH
    assert kinds["assignDelegate"] is DelegationKind.ASSIGN_DELEGATE
    assert kinds["wrapper"] is DelegationKind.WRAPPER_NO_TRANSFORM
    assert kinds["arrowPass"] is DelegationKind.RETURN_PASSTHROUGH
    assert kinds["transform"] is DelegationKind.NONE
    assert kinds["inner"] is DelegationKind.NONE


def test_statement_count_and_call_sites() -> None:
    """``POST`` has two statements and owns the one call to ``fetchBody``."""
    result = _ts("forms.ts")
    fn = next(f for f in result.functions if f.name == "POST")
    assert fn.statement_count == 2
    sites = [c for c in result.call_sites if c.callee_name == "fetchBody"]
    assert len(sites) == 1
    assert sites[0].enclosing_function == "POST"
    assert result.line_count > 1


def test_call_to_top_level_function_in_same_file_is_resolved() -> None:
    """A call to a function the file defines is resolved. Serves PZA-FR-4.

    Every call to ``inner`` is checked, not just one, so a resolver that
    returned a constant for some call forms would fail here.
    """
    result = _ts("delegation.ts")
    sites = [c for c in result.call_sites if c.callee_name == "inner"]
    assert len(sites) == 5
    assert all(c.is_resolved for c in sites)


def test_this_method_call_in_same_class_is_resolved() -> None:
    """``this.audit()`` resolves against the enclosing class's methods. Serves PZA-FR-4."""
    result = _ts("names.ts")
    sites = [c for c in result.call_sites if c.callee_name == "audit"]
    assert [(c.enclosing_function, c.is_resolved) for c in sites] == [("Account.deposit", True)]


def test_call_to_name_not_defined_in_file_is_unresolved() -> None:
    """Calls to names the file does not define stay unresolved. Serves PZA-FR-4.

    Paired with the two resolved tests above, this pins ``is_resolved`` from
    both sides, so hard-coding it to either value fails the suite.
    """
    forms = [c for c in _ts("forms.ts").call_sites if c.callee_name == "fetchBody"]
    assert [c.is_resolved for c in forms] == [False]
    names = {c.callee_name: c.is_resolved for c in _ts("names.ts").call_sites}
    assert names["external"] is False
    assert names["log"] is False


def test_accessor_pair_and_static_instance_clash_get_distinct_names() -> None:
    """Qualified names stay unique within a class. Serves PZA-FR-4.

    A get/set pair shares one property name and a static and an instance
    method may share one method name, so the adapter suffixes them with
    ``[getter]``/``[setter]`` and ``@L<line>``. The line in the suffix is
    that of the second ``create`` in ``names.ts``.
    """
    result = _ts("names.ts")
    names = [f.qualified_name for f in result.functions]
    assert names == [
        "Account.balance[getter]",
        "Account.balance[setter]",
        "Account.create",
        "Account.create@L16",
        "Account.deposit",
        "Account.audit",
    ]
    assert len(set(names)) == len(names)
    assert result.classes[0].method_qualified_names == tuple(names)
    assert result.ok


def test_shape_hash_ignores_identifier_and_literal_renames() -> None:
    """The ``shapes_a.ts`` and ``shapes_b.ts`` functions share a shape hash."""
    a = _ts("shapes_a.ts").functions[0]
    b = _ts("shapes_b.ts").functions[0]
    assert a.name != b.name
    assert a.ast_hash == b.ast_hash


def test_shape_hash_differs_for_every_distinct_fixture_shape() -> None:
    """No two ``flow.ts`` functions share a shape hash. Serves PZA-FR-4.

    The rename test above only proves equal shapes hash equally, which a
    constant hash also satisfies. The five ``flow.ts`` functions each use a
    different control-flow construct, so comparing all of them, not just one
    pair, also fails a hash that looks only at something they share, such as
    the node type or the parameter count.
    """
    hashes = {f.name: f.ast_hash for f in _ts("flow.ts").functions}
    assert set(hashes) == {"branches", "loops", "guarded", "pick", "pickValue"}
    assert hashes["branches"] != hashes["loops"]
    assert len(set(hashes.values())) == len(hashes)


def test_shape_hash_changes_when_one_statement_is_added() -> None:
    """One extra statement in the body changes the shape hash. Serves PZA-FR-4.

    The two sources are built from one template and differ by a single
    ``second;`` statement, so only the body's statement list can explain the
    difference. A hash that read just the signature, or just the
    control-flow nodes, would give both the same value.
    """
    template = (
        "export function total(first: number, second: number): number {{\n"
        "  if (first > 10) {{\n    return second + 5;\n  }}\n{extra}  return first;\n}}\n"
    )
    shorter = TYPESCRIPT_ADAPTER.parse_source(template.format(extra="").encode(), "a.ts")
    longer = TYPESCRIPT_ADAPTER.parse_source(template.format(extra="  second;\n").encode(), "b.ts")
    assert shorter.ok
    assert longer.ok
    assert longer.functions[0].statement_count == shorter.functions[0].statement_count + 1
    assert shorter.functions[0].ast_hash != longer.functions[0].ast_hash
    assert shorter.functions[0].ast_hash == _ts("shapes_a.ts").functions[0].ast_hash


def test_malformed_file_yields_syntax_error_with_partial_output() -> None:
    """``malformed.ts`` yields a ``SYNTAX`` error and still the ``good`` Function."""
    result = _ts("malformed.ts")
    assert not result.ok
    assert result.errors[0].kind is ParseErrorKind.SYNTAX
    assert "good" in {f.name for f in result.functions}


def test_bare_ampersand_in_jsx_text_is_not_a_syntax_error() -> None:
    """The pinned grammar rejects a bare ``&`` in JSX text; the adapter masks it."""
    result = TSX_ADAPTER.parse_path(FIXTURES / "grammar_gaps" / "jsx_text.tsx")
    assert result.ok
    (fn,) = result.functions
    assert fn.name == "Notice"
    assert _kinds(fn.control_flow) == Counter({K.IF: 1})
    # JSX text is not code, so its words must not surface as identifiers.
    assert {"Jerry", "bug", "reports"}.isdisjoint(fn.identifier_names)
    # Nor do the words after an ``&`` in an attribute string.
    assert {"sort", "newest", "A"}.isdisjoint(fn.identifier_names)


def test_export_type_star_and_typeof_import_are_not_syntax_errors() -> None:
    """``export type *`` and a ``typeof import()`` type argument both parse clean."""
    result = _ts("grammar_gaps/type_forms.ts")
    assert result.ok
    assert [fn.name for fn in result.functions] == ["loadActual", "loadVariants"]
    # One plain form and three wider ones: an indexed access, a list of two
    # arguments with a union, and an optional call after a real ``<``.
    callees = [c.callee_name for c in result.call_sites]
    assert callees.count("importOriginal") == 4
    variants = result.functions[1]
    assert {"smaller", "indexed", "several", "optional"} <= set(variants.identifier_names)


def test_real_syntax_error_beside_a_grammar_gap_is_still_reported() -> None:
    """Masking a known gap must not hide a genuine error or move its line."""
    source = b"export const A = () => <p>Tom & Jerry</p>;\nfunction broken( {\n"
    result = TSX_ADAPTER.parse_source(source, "x.tsx")
    assert [e.source_range.line_start for e in result.errors] == [2]
    broken_compare = b'const m = a < typeof import("./x") > ;\n'
    assert not TYPESCRIPT_ADAPTER.parse_source(broken_compare, "x.ts").ok
    assert not TSX_ADAPTER.parse_source(b"const A = <p>{a & }</p>;\n", "x.tsx").ok
    # A ``;`` ends the search for the ``<``, so two statements are not joined.
    two_statements = b'const m = a < 1; import("./x") > ();\n'
    assert not TYPESCRIPT_ADAPTER.parse_source(two_statements, "x.ts").ok


def test_unreadable_path_is_io_error(tmp_path: Path) -> None:
    """Parsing a path that does not exist yields one ``IO`` error."""
    result = TYPESCRIPT_ADAPTER.parse_path(tmp_path / "missing.ts")
    assert [e.kind for e in result.errors] == [ParseErrorKind.IO]


def _hash_of_return(expression: str) -> str:
    """Return the shape hash of a one-line function that returns `expression`."""
    source = f"export function pick(a: number, b: number) {{\n  return {expression};\n}}\n"
    result = TYPESCRIPT_ADAPTER.parse_source(source.encode(), "pick.ts")
    assert result.ok
    return result.functions[0].ast_hash


def test_shape_hash_tells_boolean_operators_from_arithmetic() -> None:
    """``a + b`` and ``a && b`` bodies hash differently. Serves PZA-FR-4 and PZA-FR-5.

    tree-sitter prints the same s-expression for every binary expression, so
    a hash of that text alone gives all four bodies one value although only
    the boolean ones carry a BOOLEAN_SEQUENCE. Stored metrics are looked up
    by this hash, so equal hashes would hand one function the other's values.
    """
    hashes = {op: _hash_of_return(f"a {op} b") for op in ("+", "&&", "||", "??")}
    assert len(set(hashes.values())) == 4


def test_shape_hash_ignores_which_arithmetic_operator_is_used() -> None:
    """``a + b``, ``a - b`` and ``a < b`` share one hash. Serves PZA-FR-4.

    No metric reads an arithmetic or comparison operator, so the hash stays
    blind to them, as it is to identifiers and literals.
    """
    assert _hash_of_return("a + b") == _hash_of_return("a - b") == _hash_of_return("a < b")


def test_shape_hash_ties_each_operator_to_its_own_expression() -> None:
    """Swapping two operators between expressions changes the hash. Serves PZA-FR-4.

    ``f(a && b, a + b)`` and ``f(a + b, a && b)`` hold the same operators in
    the same tree shape, so a hash that only counted operators would match.
    """
    assert _hash_of_return("pick(a && b, a + b)") != _hash_of_return("pick(a + b, a && b)")


def test_sexp_text_matches_tree_sitter_for_every_named_node() -> None:
    """``sexp_text`` must print what ``str(node)`` prints, or stored hashes change.

    Checked on every named node of every fixture, in all three grammars,
    plus sources chosen for the special spellings: comments between
    tokens, ``ERROR`` nodes, ``(MISSING ...)`` and ``(UNEXPECTED ...)``.
    """
    fixtures = Path(__file__).parent / "fixtures"
    grammars = {
        ".py": tree_sitter_python.language(),
        ".ts": tree_sitter_typescript.language_typescript(),
        ".tsx": tree_sitter_typescript.language_tsx(),
    }
    sources = [(p.suffix, p.read_bytes()) for p in fixtures.rglob("*") if p.suffix in grammars]
    sources += [
        (".ts", b"/*a*/ function /*b*/ f(/*c*/ a, b) /*d*/ { if (a /*e*/ && b) {} else /*f*/ {} }"),
        (
            ".ts",
            b"function f( { if (a { return ] }\nclass { foo( } const = ; let x = 1 +; @@ `a${b",
        ),
        (".ts", b"function f(a) { return a + }\nfunction g() { x(; }\n"),
        (".tsx", b"const a = <div x={1}>{/* c */}<b>t</b></div>; function f() { return <a><</a> }"),
        (".py", b"def f(a, # c\n  b):\n  return a + b # d\n"),
        (".py", b"def f(:\n  return )\nclass :\n x = = 3\n  if a b:\n ?? $\n"),
    ]
    printed = ""
    for suffix, source in sources:
        root = Parser(Grammar(grammars[suffix])).parse(source).root_node
        printed += str(root)
        stack = [root]
        while stack:
            node = stack.pop()
            if node.is_named:
                assert sexp_text(node) == str(node), source[:60]
            stack.extend(node.children)
    for spelling in ("(comment)", "(ERROR", "(MISSING", "(UNEXPECTED"):
        assert spelling in printed
