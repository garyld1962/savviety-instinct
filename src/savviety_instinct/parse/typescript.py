"""TypeScript and TSX LanguageAdapters using tree-sitter-typescript.

One implementation serves two grammars. The package ships separate
tree-sitter grammars for ``.ts`` and ``.tsx`` because JSX makes `<T>x`
ambiguous, so the adapter class takes its grammar as a constructor
argument and two singletons, ``typescript`` and ``tsx``, are registered.
Both report ``Language.TYPESCRIPT`` because TSX is a grammar of
TypeScript, not a language of its own, and adding a second enum member
would split every per-language rule table for no gain.

Control flow maps onto the existing ``ControlFlowNodeKind`` members only,
so no metric code or metric version changes: ``switch`` is ``MATCH``,
each ``case``/``default`` arm is ``CASE``, ``do...while`` is ``WHILE`` and
``catch`` is ``EXCEPT``. Anonymous callbacks never become a Function;
their statements, control flow and identifiers count toward the enclosing
Function, because the reader of that Function has to understand them
too.

The swallowed-exception count follows the same rule: a ``catch`` inside
an anonymous callback, a nested function or a class defined in a Function
counts toward the enclosing Function, because nothing under a Function is
a Function of its own and the handler would otherwise be counted nowhere.

The pinned grammar (tree-sitter-typescript 0.23) rejects a few forms the
TypeScript compiler accepts. No newer grammar loads under the pinned
tree-sitter, so :func:`_parse_tolerating_grammar_gaps` masks the known
forms and parses again, which keeps valid code out of the syntax errors
without changing what a real syntax error reports. Serves PZA-FR-4,
PZA-FR-5, PZA-FR-6 and PZA-FR-7.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path

import tree_sitter_typescript as tsts
from tree_sitter import Language as TSLanguage
from tree_sitter import Node, Parser, Tree

from savviety_instinct.core.types import Language, SourceRange
from savviety_instinct.parse._read import read_and_parse
from savviety_instinct.parse.doc_quality import classify_doc_quality
from savviety_instinct.parse.hashing import hash_ast_sexp, sexp_text
from savviety_instinct.parse.types import (
    LOGGING_METHOD_NAMES,
    CallSiteNode,
    ClassDefNode,
    ControlFlowNode,
    ControlFlowNodeKind,
    DelegationKind,
    FunctionDefNode,
    ParseError,
    ParseErrorKind,
    ParseResult,
)

#: Loop node types mapped to the control-flow kind they report. ``do...while``
#: reports WHILE so the metric layer needs no new kind.
_LOOP_KINDS: dict[str, ControlFlowNodeKind] = {
    "for_statement": ControlFlowNodeKind.FOR,
    "for_in_statement": ControlFlowNodeKind.FOR,
    "while_statement": ControlFlowNodeKind.WHILE,
    "do_statement": ControlFlowNodeKind.WHILE,
}

#: Operators that form a BOOLEAN_SEQUENCE. ``??`` is included because it
#: branches on nullishness just as ``||`` branches on falsiness.
_BOOLEAN_OPERATORS: frozenset[str] = frozenset({"&&", "||", "??"})

#: Statement node types counted by :func:`_count_statements`. Switch arms
#: are excluded because they are structure, not statements; ``catch_clause``
#: is included so each handler counts once, as ``except`` does in Python.
_STATEMENT_NODE_TYPES: frozenset[str] = frozenset(
    {
        "expression_statement",
        "lexical_declaration",
        "variable_declaration",
        "return_statement",
        "if_statement",
        "for_statement",
        "for_in_statement",
        "while_statement",
        "do_statement",
        "try_statement",
        "catch_clause",
        "switch_statement",
        "throw_statement",
        "break_statement",
        "continue_statement",
        "function_declaration",
        "generator_function_declaration",
        "class_declaration",
    }
)

#: Node types that are a function value when assigned to a name.
_FUNCTION_VALUE_TYPES: frozenset[str] = frozenset(
    {"arrow_function", "function_expression", "generator_function"}
)

#: Node types that name a variable or class field holding a function value.
#: A computed or string-literal field name is left out, and
#: ``private_property_identifier`` is the ``#name`` of a private field.
_FUNCTION_NAME_TYPES: frozenset[str] = frozenset(
    {"identifier", "property_identifier", "private_property_identifier"}
)

#: Node types that wrap an expression without changing the value it yields:
#: parentheses, ``as`` and ``satisfies`` casts and the ``!`` non-null
#: assertion. A function value inside any of them is still that function.
_TRANSPARENT_WRAPPER_TYPES: frozenset[str] = frozenset(
    {"parenthesized_expression", "as_expression", "satisfies_expression", "non_null_expression"}
)

#: Node types that are a function declaration with its own name field.
_FUNCTION_DECL_TYPES: frozenset[str] = frozenset(
    {"function_declaration", "generator_function_declaration"}
)

#: Node types that introduce a class scope for method qualification.
_CLASS_TYPES: frozenset[str] = frozenset({"class_declaration", "abstract_class_declaration"})

#: Node types whose text is an identifier occurrence for ``identifier_names``.
_IDENTIFIER_TYPES: frozenset[str] = frozenset(
    {"identifier", "property_identifier", "shorthand_property_identifier"}
)


#: Most mask-and-reparse passes one file gets. Each pass repairs every gap
#: the current tree shows, so real files settle in one or two; the bound
#: only caps the cost of a file that is broken in a way that keeps
#: exposing new candidates.
_MAX_REPAIR_PASSES: int = 8

#: How many bytes before a stray ``>`` are searched for the type-argument
#: list it closes, so one repair never rescans the whole file.
_TYPE_ARGUMENT_LOOKBEHIND: int = 512

#: An import type, ``import("...")``, the one thing the grammar cannot read
#: inside a call's type arguments. A type-argument list is masked only when
#: it holds one, so a stray ``>`` with any other cause stays an error.
_IMPORT_TYPE: re.Pattern[bytes] = re.compile(rb"\bimport\s*\(")

#: The bracket pairs that must balance between a ``<`` and the ``>`` that
#: closes it.
_BRACKET_PAIRS: tuple[tuple[bytes, bytes], ...] = (
    (b"<", b">"),
    (b"(", b")"),
    (b"[", b"]"),
    (b"{", b"}"),
)


def _source_range(node: Node, file_path: str) -> SourceRange:
    """Convert tree-sitter's 0-indexed rows to the 1-indexed rows editors show.

    The start column is kept 0-indexed; it only tells same-line nodes apart.
    """
    return SourceRange(
        file_path=file_path,
        line_start=node.start_point[0] + 1,
        line_end=node.end_point[0] + 1,
        col_start=node.start_point[1],
    )


def _text(node: Node, source: bytes) -> str:
    """Return the source text of `node`, replacing undecodable bytes."""
    return source[node.start_byte : node.end_byte].decode("utf-8", errors="replace")


def _cfn(
    kind: ControlFlowNodeKind,
    node: Node,
    file_path: str,
    depth: int,
    children: list[ControlFlowNode] | None = None,
) -> ControlFlowNode:
    """Build one control-flow node at `depth` with the given nested children."""
    return ControlFlowNode(
        kind=kind,
        source_range=_source_range(node, file_path),
        nesting_depth=depth,
        children=tuple(children or ()),
    )


def _is_boolean_operator(node: Node) -> bool:
    """True when `node` is a ``&&``, ``||`` or ``??`` binary expression."""
    if node.type != "binary_expression":
        return False
    operator = node.child_by_field_name("operator")
    return operator is not None and operator.type in _BOOLEAN_OPERATORS


def _is_nested_boolean(node: Node) -> bool:
    """True when a boolean ancestor, reached only through parentheses or other
    boolean operators, already owns this sequence.

    One sequence yields one node (Sonar semantics: per group, not per
    operator). The climb stops at any other node type, so a boolean inside a
    call argument starts a new sequence. Serves PZA-FR-5.
    """
    parent = node.parent
    while parent is not None and (
        parent.type == "parenthesized_expression" or _is_boolean_operator(parent)
    ):
        if _is_boolean_operator(parent):
            return True
        parent = parent.parent
    return False


@dataclass(eq=False)
class _PendingCfn:
    """A control-flow node whose children are still being collected.

    ``ControlFlowNode`` is frozen and holds its children as a tuple, so it
    cannot be built until every child exists. The iterative walk in
    :func:`_walk_cfns` therefore records each node in this mutable form
    first and freezes the whole tree afterwards. ``eq=False`` keeps
    identity hashing, so an instance can key the freeze step's lookup.
    Serves PZA-FR-5.
    """

    kind: ControlFlowNodeKind
    """The control-flow kind the finished node reports."""

    node: Node
    """The syntax node the finished node takes its source range from."""

    depth: int
    """The nesting depth the finished node reports."""

    kids: list[_PendingCfn] = field(default_factory=list)
    """Control flow nested inside this node, in source order."""


class _Step(Enum):
    """What :func:`_walk_cfns` does with a syntax node taken off its stack.

    ``ELIF``, ``ELSE`` and ``CASE`` exist because those nodes must be emitted
    after the control flow of an earlier sibling expression (an ``if``
    condition, a ``switch`` value), which is itself still on the stack. They
    are queued behind it as steps rather than emitted at once.
    """

    WALK = auto()
    """Dispatch on the node's type; the step every ordinary node gets."""

    ELIF = auto()
    """The node is the ``if_statement`` of an ``else if``; emit it as ELIF."""

    ELSE = auto()
    """The node is a plain ``else_clause``; emit ELSE with its body nested."""

    CASE = auto()
    """The node is a ``case`` or ``default`` arm; emit CASE with its body nested."""


#: One unit of work for :func:`_walk_cfns`: the step, the syntax node, the
#: nesting depth, and the list that receives what the step emits.
_Task = tuple[_Step, Node, int, list[_PendingCfn]]


def _emit(
    kind: ControlFlowNodeKind, node: Node, depth: int, out: list[_PendingCfn]
) -> list[_PendingCfn]:
    """Append a pending node to `out` and return the list its children go in."""
    pending = _PendingCfn(kind, node, depth)
    out.append(pending)
    return pending.kids


def _child_tasks(
    node: Node, depth: int, out: list[_PendingCfn], skip: Node | None = None
) -> list[_Task]:
    """Return a WALK task for every child of `node` except `skip`, at the same `depth`."""
    return [
        (_Step.WALK, child, depth, out)
        for child in node.children
        if skip is None or child.id != skip.id
    ]


def _walk_if(node: Node, depth: int, out: list[_PendingCfn], *, is_elif: bool) -> list[_Task]:
    """Emit an IF or ELIF, then queue its body, its condition and the rest of the chain.

    tree-sitter nests ``else if`` as an ``else_clause`` holding an
    ``if_statement``. The adapter flattens that to ELIF and ELSE siblings at
    the same depth, the layout the Python adapter produces, so the cognitive
    rule table treats both languages alike. The next link is queued, not
    called, so a long ``else if`` chain costs no Python stack.
    """
    kind = ControlFlowNodeKind.ELIF if is_elif else ControlFlowNodeKind.IF
    kids = _emit(kind, node, depth, out)
    tasks: list[_Task] = []
    consequence = node.child_by_field_name("consequence")
    if consequence is not None:
        tasks.append((_Step.WALK, consequence, depth + 1, kids))
    condition = node.child_by_field_name("condition")
    if condition is not None:
        tasks.append((_Step.WALK, condition, depth, out))
    alternative = node.child_by_field_name("alternative")
    if alternative is not None:
        tasks.append(_alternative_task(alternative, depth, out))
    return tasks


def _alternative_task(alternative: Node, depth: int, out: list[_PendingCfn]) -> _Task:
    """Queue an ``else_clause`` as ELIF when it only wraps an ``if``, else as ELSE.

    This is the step that flattens ``else if`` into the Python adapter's
    ELIF layout. The wrapped statement is found with
    :func:`_first_code_child`, so ``else /* note */ if (x) {}`` is still an
    ELIF and not an ELSE.
    """
    inner = _first_code_child(alternative)
    if inner is not None and inner.type == "if_statement":
        return (_Step.ELIF, inner, depth, out)
    return (_Step.ELSE, alternative, depth, out)


def _walk_else(node: Node, depth: int, out: list[_PendingCfn]) -> list[_Task]:
    """Emit ELSE for a plain ``else_clause`` and queue its body one level down.

    The body is found with :func:`_first_code_child`. Taking the first named
    child walked a comment written between ``else`` and its block instead of
    the block, which dropped the whole branch's control flow.
    """
    kids = _emit(ControlFlowNodeKind.ELSE, node, depth, out)
    inner = _first_code_child(node)
    return [] if inner is None else [(_Step.WALK, inner, depth + 1, kids)]


def _first_code_child(node: Node) -> Node | None:
    """Return the first named child of `node` that is not a comment, or None.

    tree-sitter keeps a comment as a named child wherever it is written, so
    "the first named child" is not a safe way to reach the statement or
    expression a node wraps. Serves PZA-FR-4.
    """
    return next((c for c in node.children if c.is_named and c.type != "comment"), None)


def _walk_switch(node: Node, depth: int, out: list[_PendingCfn]) -> list[_Task]:
    """Emit a MATCH marker, then queue the switch value and one CASE step per arm.

    MATCH carries no children, as in the Python adapter, so arms are
    parallel siblings and their bodies nest one level down.
    """
    _emit(ControlFlowNodeKind.MATCH, node, depth, out)
    tasks: list[_Task] = []
    value = node.child_by_field_name("value")
    if value is not None:
        tasks.append((_Step.WALK, value, depth, out))
    body = node.child_by_field_name("body")
    if body is not None:
        tasks.extend(
            (_Step.CASE, arm, depth, out)
            for arm in body.children
            if arm.type in ("switch_case", "switch_default")
        )
    return tasks


def _walk_case(arm: Node, depth: int, out: list[_PendingCfn]) -> list[_Task]:
    """Emit CASE for one arm; its body nests under it, its value stays a sibling.

    The arm's value expression (``case a || b:``) is evaluated to choose the
    arm, not inside it, so its control flow is emitted after the CASE at the
    switch's own depth.
    """
    kids = _emit(ControlFlowNodeKind.CASE, arm, depth, out)
    arm_value = arm.child_by_field_name("value")
    tasks = _child_tasks(arm, depth + 1, kids, skip=arm_value)
    if arm_value is not None:
        tasks.append((_Step.WALK, arm_value, depth, out))
    return tasks


def _walk_try(node: Node, depth: int, out: list[_PendingCfn]) -> list[_Task]:
    """Emit TRY, then an EXCEPT sibling for the ``catch`` clause, then queue ``finally``.

    The ``finally`` block gets no node of its own, because
    ``ControlFlowNodeKind`` has none for it and it is not a branch: it always
    runs. Its contents are walked at the depth of the ``try``, so an ``if``
    inside ``finally`` is a sibling of TRY and EXCEPT.
    """
    tasks: list[_Task] = []
    try_kids = _emit(ControlFlowNodeKind.TRY, node, depth, out)
    body = node.child_by_field_name("body")
    if body is not None:
        tasks.append((_Step.WALK, body, depth + 1, try_kids))
    handler = node.child_by_field_name("handler")
    if handler is not None:
        handler_kids = _emit(ControlFlowNodeKind.EXCEPT, handler, depth, out)
        handler_body = handler.child_by_field_name("body")
        if handler_body is not None:
            tasks.append((_Step.WALK, handler_body, depth + 1, handler_kids))
    finalizer = node.child_by_field_name("finalizer")
    if finalizer is not None:
        tasks.append((_Step.WALK, finalizer, depth, out))
    return tasks


def _walk_loop(node: Node, depth: int, out: list[_PendingCfn]) -> list[_Task]:
    """Emit FOR or WHILE; queue its body one level down and its header at the loop's depth.

    The header (``for (...)`` or the ``while`` condition) is walked as a
    sibling, so a ``&&`` in it counts without a nesting penalty.
    """
    body = node.child_by_field_name("body")
    kids = _emit(_LOOP_KINDS[node.type], node, depth, out)
    tasks: list[_Task] = [] if body is None else [(_Step.WALK, body, depth + 1, kids)]
    return tasks + _child_tasks(node, depth, out, skip=body)


def _walk_plain_if(node: Node, depth: int, out: list[_PendingCfn]) -> list[_Task]:
    """Walk an ``if_statement`` that heads its chain, so it emits IF and not ELIF."""
    return _walk_if(node, depth, out, is_elif=False)


#: Statement types that own a body, mapped to the walker that emits them.
#: A lookup rather than one ``if`` per type, so adding a statement kind
#: adds an entry instead of another branch in :func:`_walk_node`.
_STATEMENT_WALKERS: dict[str, Callable[[Node, int, list[_PendingCfn]], list[_Task]]] = {
    "if_statement": _walk_plain_if,
    **dict.fromkeys(_LOOP_KINDS, _walk_loop),
    "try_statement": _walk_try,
    "switch_statement": _walk_switch,
}


def _walk_node(node: Node, depth: int, out: list[_PendingCfn]) -> list[_Task]:
    """Emit what `node` itself contributes and return the tasks for what is under it.

    Nested function values are walked like any other node, at the same
    depth, so an anonymous callback's branches count toward the enclosing
    Function (PZA-FR-4). Loop headers, ternaries and switch values are walked
    too, so a ``&&`` inside ``while (a && b)`` is not lost; the Python adapter
    leaves those out, which this adapter treats as an undercount rather than
    a rule to copy.
    """
    node_type = node.type
    walker = _STATEMENT_WALKERS.get(node_type)
    if walker is not None:
        return walker(node, depth, out)
    if node_type == "ternary_expression":
        _emit(ControlFlowNodeKind.TERNARY, node, depth, out)
    elif _is_boolean_operator(node) and not _is_nested_boolean(node):
        _emit(ControlFlowNodeKind.BOOLEAN_SEQUENCE, node, depth, out)
    return _child_tasks(node, depth, out)


def _freeze(top: list[_PendingCfn], file_path: str) -> list[ControlFlowNode]:
    """Turn the pending tree under `top` into immutable ``ControlFlowNode`` values.

    Parents are listed before their children and then built in reverse, so
    every child is frozen before the parent that holds it, without recursion.
    """
    order: list[_PendingCfn] = []
    stack = list(top)
    while stack:
        pending = stack.pop()
        order.append(pending)
        stack.extend(pending.kids)
    built: dict[_PendingCfn, ControlFlowNode] = {}
    for pending in reversed(order):
        built[pending] = _cfn(
            pending.kind,
            pending.node,
            file_path,
            pending.depth,
            [built[kid] for kid in pending.kids],
        )
    return [built[pending] for pending in top]


def _walk_cfns(node: Node, file_path: str, depth: int, out: list[ControlFlowNode]) -> None:
    """Collect control-flow nodes under `node` into `out`, in source order.

    The walk uses an explicit stack, as :func:`_count_statements` and
    :func:`_collect_identifiers` do, and not recursion. A recursive walk
    spends Python stack frames on every syntax level, so one generated or
    minified file with a long ``a + b + c + ...`` expression raised
    ``RecursionError`` and aborted the whole scan. Catching that error per
    file was the alternative; it was rejected because it drops a file the
    parser read without trouble.

    Each task's follow-up tasks are pushed in reverse, so they pop in source
    order and each output list receives its nodes in the order the recursive
    walk produced them. Serves PZA-FR-4 and PZA-FR-5.
    """
    top: list[_PendingCfn] = []
    stack: list[_Task] = [(_Step.WALK, node, depth, top)]
    while stack:
        step, current, current_depth, target = stack.pop()
        if step is _Step.WALK:
            tasks = _walk_node(current, current_depth, target)
        elif step is _Step.ELIF:
            tasks = _walk_if(current, current_depth, target, is_elif=True)
        elif step is _Step.ELSE:
            tasks = _walk_else(current, current_depth, target)
        else:
            tasks = _walk_case(current, current_depth, target)
        stack.extend(reversed(tasks))
    out.extend(_freeze(top, file_path))


def _count_statements(body: Node) -> int:
    """Count executable statements under `body`, nested callbacks included.

    An expression-bodied arrow function has no statement node, so it counts
    as one implicit ``return``. Pure string statements (``"use strict"``)
    are directives, not work, and are skipped.
    """
    count = 0 if body.type == "statement_block" else 1
    stack = [body]
    while stack:
        node = stack.pop()
        if node.type in _STATEMENT_NODE_TYPES and not _is_directive(node):
            count += 1
        stack.extend(node.children)
    return count


def _is_directive(node: Node) -> bool:
    """True for an expression statement holding only a string literal."""
    if node.type != "expression_statement":
        return False
    named = [c for c in node.children if c.is_named]
    return len(named) == 1 and named[0].type == "string"


def _collect_identifiers(body: Node, source: bytes) -> tuple[str, ...]:
    """Collect every identifier occurrence in `body`, duplicates kept.

    Nested functions are not skipped, unlike in Python: the closed rule for
    this adapter is that nested callbacks belong to the enclosing Function.
    """
    out: list[str] = []
    stack = [body]
    while stack:
        node = stack.pop()
        if node.type in _IDENTIFIER_TYPES:
            out.append(_text(node, source))
            continue
        stack.extend(node.children)
    return tuple(out)


def _extract_parameter_names(func: Node, source: bytes) -> tuple[str, ...]:
    """Return plain-identifier parameter names in declaration order.

    Destructured and ``this`` parameters are omitted, as the Python adapter
    omits ``*args``: the field only feeds the delegation rule, which needs
    plain names.
    """
    single = func.child_by_field_name("parameter")
    if single is not None and single.type == "identifier":
        return (_text(single, source),)
    params = func.child_by_field_name("parameters")
    if params is None:
        return ()
    names: list[str] = []
    for child in params.children:
        if child.type in ("required_parameter", "optional_parameter"):
            pattern = child.child_by_field_name("pattern")
            if pattern is not None and pattern.type == "identifier":
                names.append(_text(pattern, source))
    return tuple(names)


def _call_is_passthrough(call: Node, source: bytes, parameter_names: tuple[str, ...]) -> bool:
    """True when `call` is ``f(a, b)`` with a plain callee and the leading
    parameters passed through unchanged and in order.

    Member callees (``this.f(a)``) are rejected for the same reason the
    Python rule rejects attribute calls: the target may transform its input.
    """
    func = call.child_by_field_name("function")
    if func is None or func.type != "identifier":
        return False
    args = call.child_by_field_name("arguments")
    if args is None:
        return not parameter_names
    passed: list[str] = []
    for child in args.children:
        if not child.is_named:
            continue
        if child.type != "identifier":
            return False
        passed.append(_text(child, source))
    return tuple(passed) == parameter_names[: len(passed)]


def _statements_of(body: Node) -> list[Node]:
    """Return the direct statements of a block, ignoring directives and comments."""
    return [c for c in body.children if c.is_named and c.type != "comment" and not _is_directive(c)]


def _returned_call(stmt: Node) -> Node | None:
    """Return the call in ``return f(...)``, or None for anything else."""
    if stmt.type != "return_statement":
        return None
    named = [c for c in stmt.children if c.is_named]
    return named[0] if len(named) == 1 and named[0].type == "call_expression" else None


def _declared_call(stmt: Node, source: bytes) -> tuple[str, Node] | None:
    """Return ``(name, call)`` for ``const name = f(...)``, else None."""
    if stmt.type != "lexical_declaration":
        return None
    declarators = [c for c in stmt.children if c.type == "variable_declarator"]
    if len(declarators) != 1:
        return None
    name = declarators[0].child_by_field_name("name")
    value = declarators[0].child_by_field_name("value")
    if (
        name is None
        or value is None
        or name.type != "identifier"
        or value.type != "call_expression"
    ):
        return None
    return _text(name, source), value


def _classify_delegation(
    body: Node, source: bytes, parameter_names: tuple[str, ...]
) -> DelegationKind:
    """Classify a body as a trivial wrapper, with the Python adapter's meanings.

    An expression-bodied arrow ``(a) => f(a)`` is RETURN_PASSTHROUGH, since
    it is the same shape as ``return f(a)``. ``await f(a)`` is NONE, as it
    is in Python, so the two languages share one known gap.
    """
    if body.type == "call_expression":
        ok = _call_is_passthrough(body, source, parameter_names)
        return DelegationKind.RETURN_PASSTHROUGH if ok else DelegationKind.NONE
    if body.type != "statement_block":
        return DelegationKind.NONE
    stmts = _statements_of(body)
    if len(stmts) == 1:
        stmt = stmts[0]
        call = _returned_call(stmt)
        if call is not None and _call_is_passthrough(call, source, parameter_names):
            return DelegationKind.RETURN_PASSTHROUGH
        if stmt.type == "expression_statement":
            named = [c for c in stmt.children if c.is_named]
            if (
                len(named) == 1
                and named[0].type == "call_expression"
                and _call_is_passthrough(named[0], source, parameter_names)
            ):
                return DelegationKind.WRAPPER_NO_TRANSFORM
        return DelegationKind.NONE
    if len(stmts) == 2:
        declared = _declared_call(stmts[0], source)
        returned = [c for c in stmts[1].children if c.is_named]
        if (
            declared is not None
            and stmts[1].type == "return_statement"
            and len(returned) == 1
            and returned[0].type == "identifier"
            and _text(returned[0], source) == declared[0]
            and _call_is_passthrough(declared[1], source, parameter_names)
        ):
            return DelegationKind.ASSIGN_DELEGATE
    return DelegationKind.NONE


def _silent_handlers(body: Node, source: bytes, file_path: str) -> tuple[SourceRange, ...]:
    """Locate the ``catch`` clauses under `body` that swallow the error.

    Each range spans the ``catch`` clause alone, and the ranges come in
    source order whatever order the walk meets them in.

    The walk visits every node under the body, so a silent ``catch``
    nested in another handler counts, and so does one inside an anonymous
    callback, a named nested function or a class defined in the body.
    :func:`_collect_functions` stops at the first named Function on each
    path, so nothing under a Function is a Function of its own: stopping
    at a nested scope would count that handler for no Function at all.
    Its statements already count toward the enclosing Function, and its
    handlers follow them. The Python adapter applies the same rule.
    Serves PZA-FR-7 and PZA-FR-9.
    """
    found: list[SourceRange] = []
    stack: list[Node] = list(body.children)
    while stack:
        node = stack.pop()
        if node.type == "catch_clause":
            block = node.child_by_field_name("body")
            if block is not None and all(
                _is_silent_statement(stmt, source)
                for stmt in block.children
                if stmt.is_named and stmt.type != "comment"
            ):
                found.append(_source_range(node, file_path))
        stack.extend(node.children)
    return tuple(sorted(found, key=lambda r: (r.line_start, r.col_start)))


def _is_silent_statement(stmt: Node, source: bytes) -> bool:
    """True when `stmt` lets a caught error vanish without acting on it.

    Allowed: an empty statement, a logging call, and a return of nothing,
    ``null``, ``undefined``, ``false``, ``{}`` or ``[]``. Anything else,
    ``throw`` and ``process.exit`` included, means the handler acts on the
    error. Serves PZA-FR-7.
    """
    named = [c for c in stmt.children if c.is_named and c.type != "comment"]
    if stmt.type == "empty_statement":
        return True
    if stmt.type == "return_statement":
        return not named or (len(named) == 1 and _is_empty_value(named[0]))
    if stmt.type != "expression_statement" or len(named) != 1:
        return False
    return named[0].type == "call_expression" and _is_logging_call(named[0], source)


def _is_empty_value(node: Node) -> bool:
    """True for ``null``, ``undefined``, ``false``, ``{}`` and ``[]``."""
    if node.type in ("null", "undefined", "false"):
        return True
    return node.type in ("object", "array") and not any(
        c.is_named and c.type != "comment" for c in node.children
    )


def _is_logging_call(call: Node, source: bytes) -> bool:
    """True for ``console.<any>(...)`` and ``<any>.<logging method>(...)``."""
    func = call.child_by_field_name("function")
    if func is None or func.type != "member_expression":
        return False
    obj = func.child_by_field_name("object")
    prop = func.child_by_field_name("property")
    if obj is not None and obj.type == "identifier" and _text(obj, source) == "console":
        return True
    return prop is not None and _text(prop, source) in LOGGING_METHOD_NAMES


def _strip_jsdoc(text: str) -> str:
    """Remove ``/**``, ``*/`` and each line's leading ``*`` from a JSDoc comment."""
    inner = text[3:-2] if text.endswith("*/") else text[3:]
    return "\n".join(line.strip().removeprefix("*").strip() for line in inner.splitlines())


def _owns_line(comment: Node) -> bool:
    """True when no earlier code shares the comment's first line.

    A trailing ``foo(); // note`` describes ``foo()``, not the declaration
    on the next line, so it is not a doc comment.
    """
    prev = comment.prev_sibling
    return prev is None or prev.end_point[0] < comment.start_point[0]


def _doc_anchor(node: Node) -> Node:
    """Return the node a doc comment for `node` sits directly above.

    That is the whole statement (``const`` declaration, then ``export``)
    and, for a class member, its first decorator; see :func:`_leading_doc`
    for why each step is needed.
    """
    anchor = node
    if anchor.type == "variable_declarator" and anchor.parent is not None:
        anchor = anchor.parent
    if anchor.parent is not None and anchor.parent.type == "export_statement":
        anchor = anchor.parent
    while anchor.prev_sibling is not None and anchor.prev_sibling.type == "decorator":
        anchor = anchor.prev_sibling
    return anchor


def _leading_doc(node: Node, source: bytes) -> str | None:
    """Return the doc comment directly above the declaration `node`, or None.

    The comment is looked for above the whole statement, so the doc of
    ``export const f = () => ...`` sits above ``export``. A JSDoc block
    (``/**``) or a run of ``//`` line comments counts; a plain ``/* */``
    block does not, because by convention it is a note or a licence
    header. A blank line between comment and declaration detaches it.

    The grammar makes a class member's decorators siblings of its
    ``method_definition``, not children, so the search starts above the
    first decorator. Without that step the previous sibling of a
    decorated method is the decorator, and a documented Angular or
    NestJS handler would be classed MISSING.
    Serves PZA-FR-7.
    """
    anchor = _doc_anchor(node)
    lines: list[str] = []
    line = anchor.start_point[0]
    prev = anchor.prev_sibling
    while (
        prev is not None
        and prev.type == "comment"
        and prev.end_point[0] >= line - 1
        and _owns_line(prev)
    ):
        text = _text(prev, source)
        if text.startswith("/**") and not lines:
            return _strip_jsdoc(text)
        if not text.startswith("//"):
            break
        lines.append(text[2:].strip())
        line = prev.start_point[0]
        prev = prev.prev_sibling
    return "\n".join(reversed(lines)) if lines else None


def _grammar_gap_spans(tree: Tree, source: bytes) -> list[tuple[int, int, int]]:
    """Return ``(start, end, fill)`` for each ERROR that is a known grammar gap.

    Three valid forms are recognized, each by the shape the grammar gives
    its ERROR node, so an ERROR of any other shape stays a syntax error:

    - A bare ``&`` in JSX text, or one that touches the next word in a JSX
      attribute string, such as ``href="?a=1&b=2"``. The ERROR sits among
      a JSX element's children, inside an attribute's string, or swallowed
      the opening tag when recovery failed. The ``&`` becomes ``_``, which
      is ordinary text in both places.
    - ``export type * from`` and ``export type * as ns from``. The ERROR is
      the word ``type`` directly before the star. It becomes spaces, which
      leaves a plain re-export.
    - A call whose type arguments hold an import type, such as
      ``f<typeof import("./m")>()``, ``f<typeof import("./m")["default"]>()``
      or ``f<import("./m").T, string>?.()``. The grammar reads ``<`` as
      less-than and the ERROR starts at the stray ``>``. The whole
      type-argument list becomes spaces, which leaves the call. Type
      arguments are dropped rather than repaired because nothing
      downstream reads them.

    `source` must be the bytes `tree` was parsed from. Serves PZA-FR-6.
    """
    spans: list[tuple[int, int, int]] = []
    stack: list[Node] = [tree.root_node]
    while stack:
        node = stack.pop()
        stack.extend(node.children)
        if not node.is_error:
            continue
        parent = node.parent
        grandparent = parent.parent if parent is not None else None
        in_jsx_text = (
            (parent is not None and parent.type == "jsx_element")
            or any(child.type == "jsx_opening_element" for child in node.children)
            or (
                parent is not None
                and parent.type == "string"
                and grandparent is not None
                and grandparent.type == "jsx_attribute"
            )
        )
        if in_jsx_text:
            spans.extend(
                (child.start_byte, child.end_byte, ord("_"))
                for child in node.children
                if child.type in ("&", "&&")
            )
            continue
        following = node.next_sibling
        if (
            parent is not None
            and parent.type == "export_statement"
            and source[node.start_byte : node.end_byte] == b"type"
            and following is not None
            and following.type in ("*", "namespace_export")
        ):
            spans.append((node.start_byte, node.end_byte, ord(" ")))
            continue
        if not node.children or node.children[0].type != ">":
            continue
        closing = node.children[0]
        # Only a call follows its type arguments with ``(`` or ``?.(``;
        # without this check a broken comparison such as
        # ``a < typeof import("m") > ;`` would be masked into valid code.
        after = source[closing.end_byte : node.end_byte].lstrip()
        if not after.removeprefix(b"?.").lstrip().startswith(b"("):
            continue
        opening = _type_argument_start(source, closing.start_byte)
        if opening is not None:
            spans.append((opening, closing.end_byte, ord(" ")))
    return spans


def _type_argument_start(source: bytes, closing: int) -> int | None:
    """Return the offset of the ``<`` that the ``>`` at `closing` closes.

    Each ``<`` before `closing` is tried, nearest first, and the first one
    whose text up to `closing` has balanced brackets is the opener. Nearest
    first matters: an earlier ``<`` on the same line, a comparison for
    instance, must not be taken for the opener, or the code between the two
    would be masked away. Brackets are counted, not matched in order, which
    is enough because the nearest balanced candidate is tried first.

    Returns ``None`` when no opener lies within
    :data:`_TYPE_ARGUMENT_LOOKBEHIND` bytes, when a ``;`` comes first, or
    when the list holds no import type. In each case the stray ``>`` has
    some other cause and stays a syntax error. Serves PZA-FR-6.
    """
    floor = max(0, closing - _TYPE_ARGUMENT_LOOKBEHIND)
    opening = source.rfind(b"<", floor, closing)
    while opening != -1:
        # The ``>`` of an arrow in a function type closes nothing.
        inner = source[opening + 1 : closing].replace(b"=>", b"")
        if b";" in inner:
            return None
        if all(inner.count(left) == inner.count(right) for left, right in _BRACKET_PAIRS):
            return opening if _IMPORT_TYPE.search(inner) else None
        opening = source.rfind(b"<", floor, opening)
    return None


def _mask(source: bytes, spans: list[tuple[int, int, int]]) -> bytes:
    """Overwrite each span of `source` with its fill byte, keeping line breaks.

    The result has the same length and the same line breaks, so every byte
    offset and row in a tree parsed from it also addresses `source`.
    """
    masked = bytearray(source)
    for start, end, fill in spans:
        for index in range(start, end):
            if masked[index] not in b"\r\n":
                masked[index] = fill
    return bytes(masked)


def _parse_tolerating_grammar_gaps(parser: Parser, source: bytes) -> Tree:
    """Parse `source`, masking valid forms the pinned grammar rejects.

    tree-sitter cannot tell a grammar gap from a real mistake: both come
    back as ERROR nodes. Reporting them all made ``instinct run`` skip
    valid files, and reporting none would hide real syntax errors. So the
    forms listed in :func:`_grammar_gap_spans` are masked in a copy of the
    source and the copy is parsed again, until no known gap is left or
    :data:`_MAX_REPAIR_PASSES` is reached. Repeating matters because
    repairing one gap can let the parser reach the next.

    The returned tree was parsed from the masked copy, but masking keeps
    every offset, so callers read names and text from the original
    `source`. A file that is still broken after masking reports its
    remaining ERROR nodes as before. Serves PZA-FR-6.
    """
    tree = parser.parse(source)
    masked = source
    for _ in range(_MAX_REPAIR_PASSES):
        if not tree.root_node.has_error:
            break
        spans = _grammar_gap_spans(tree, masked)
        if not spans:
            break
        masked = _mask(masked, spans)
        tree = parser.parse(masked)
    return tree


def _collect_syntax_errors(tree: Tree, file_path: str) -> list[ParseError]:
    """Report each ERROR or MISSING node as a SYNTAX error with its line."""
    errors: list[ParseError] = []
    stack: list[Node] = [tree.root_node]
    while stack:
        node = stack.pop()
        if node.is_error or node.is_missing:
            errors.append(
                ParseError(
                    kind=ParseErrorKind.SYNTAX,
                    message=f"tree-sitter parse error at L{node.start_point[0] + 1}",
                    source_range=_source_range(node, file_path),
                )
            )
        stack.extend(node.children)
    return errors


def _accessor_suffix(method: Node) -> str:
    """Return ``[getter]`` or ``[setter]`` so an accessor pair gets distinct names."""
    for child in method.children:
        if child.type in ("get", "set"):
            return "[getter]" if child.type == "get" else "[setter]"
    return ""


def _function_target(node: Node, source: bytes) -> tuple[str, Node, Node] | None:
    """Recognize a named function form and return ``(name, signature, body_owner)``.

    `signature` is the node that carries parameters and a body field, and
    `body_owner` is the node hashed and ranged as the Function. Returns None
    for anything that is not a named function: anonymous callbacks, bodiless
    overload signatures and abstract methods.

    A declarator's value is unwrapped with :func:`_unwrap_transparent` before
    its type is checked, so ``const f = (() => {}) as Handler`` is a Function
    like ``const f = () => {}``. The declarator stays the name and range
    owner in both spellings.

    A private field (``#go = () => {}``) is named like any other, and its
    name keeps the ``#``, as a private method's name already does, so
    ``#go`` and ``go`` in one class stay two Functions. Serves PZA-FR-5.
    """
    if node.type in _FUNCTION_DECL_TYPES or node.type == "method_definition":
        name = node.child_by_field_name("name")
        if name is None or node.child_by_field_name("body") is None:
            return None
        return _text(name, source), node, node
    if node.type in ("variable_declarator", "public_field_definition"):
        name = node.child_by_field_name("name")
        value = _unwrap_transparent(node.child_by_field_name("value"))
        if value is not None and value.type == "call_expression":
            value = _callback_argument(value)
        if name is None or value is None or value.type not in _FUNCTION_VALUE_TYPES:
            return None
        if name.type not in _FUNCTION_NAME_TYPES:
            return None
        return _text(name, source), value, node
    return None


def _callback_argument(call: Node) -> Node | None:
    """Return the first function passed to `call`, looking through nested calls.

    ``export const task = memo(() => {...})`` binds the call's result, not
    the callback, so without this the callback had no name and, with no
    enclosing Function, was dropped from the scan with all its signals.
    The binding's name now stands for the callback, as it does for
    ``const task = () => {...}``. Nested wrappers such as
    ``memo(forwardRef(...))`` are searched too, and a call with no function
    argument returns None, so ``const n = compute(1)`` stays a plain value.
    Serves PZA-FR-4. [inferred]
    """
    arguments = call.child_by_field_name("arguments")
    if arguments is None:
        return None
    for arg in arguments.children:
        value = _unwrap_transparent(arg) if arg.is_named else None
        if value is None:
            continue
        if value.type in _FUNCTION_VALUE_TYPES:
            return value
        if value.type == "call_expression" and (found := _callback_argument(value)) is not None:
            return found
    return None


def _unwrap_transparent(value: Node | None) -> Node | None:
    """Return the expression inside any run of transparent wrappers around `value`.

    Parentheses, ``as``, ``satisfies`` and ``!`` each hold the wrapped
    expression as their first non-comment named child (a cast's type comes
    after it), and they nest in any order, so the loop peels them until
    something else is reached. Without this a function written as
    ``const f = (() => {})`` was not a named Function and, at module level,
    was left out of the scan. Serves PZA-FR-4.
    """
    while value is not None and value.type in _TRANSPARENT_WRAPPER_TYPES:
        value = _first_code_child(value)
    return value


def _shape_text(root: Node) -> str:
    """Return the text hashed as a Function's shape: its s-expression plus
    one marker per binary expression.

    tree-sitter prints only named nodes, and the TypeScript grammar keeps the
    operator of a ``binary_expression`` as an unnamed token, so ``a + b`` and
    ``a && b`` print the same s-expression although only the second yields a
    BOOLEAN_SEQUENCE and so scores differently. Functions that share a hash
    share stored metric values, so the hash has to see that difference.

    The markers are listed in pre-order, the order in which the s-expression
    prints the binary expressions, so each marker belongs to exactly one of
    them. A marker is the operator itself for ``&&``, ``||`` and ``??``, and
    ``_`` for every other operator: no metric reads an arithmetic or
    comparison operator, and keeping the hash blind to them lets ``a + b``
    and ``a - b`` still match as one shape, as identifiers and literals do.

    The walk uses an explicit stack because a long operator chain nests one
    level per operator and would exhaust Python's recursion limit. The
    s-expression comes from :func:`sexp_text` for the same reason: ``str``
    on the node recurses natively and a deep enough chain ends the process
    with SIGSEGV. Serves PZA-FR-4 and PZA-FR-5.
    """
    markers: list[str] = []
    stack: list[Node] = [root]
    while stack:
        node = stack.pop()
        if node.type == "binary_expression":
            operator = node.child_by_field_name("operator")
            token = operator.type if operator is not None else "_"
            markers.append(token if token in _BOOLEAN_OPERATORS else "_")
        stack.extend(reversed(node.children))
    return f"{sexp_text(root)} operators: {' '.join(markers)}"


def _build_function(
    node: Node, source: bytes, file_path: str, enclosing_class: str | None, seen: set[str]
) -> FunctionDefNode | None:
    """Project one named function form into a ``FunctionDefNode``, or None.

    Duplicate qualified names (overloads, accessor pairs) get a suffix so
    the artifact name stays unique, mirroring the Python adapter. The shape
    hash covers :func:`_shape_text`, not the bare s-expression, so a boolean
    operator changes it.
    """
    target = _function_target(node, source)
    if target is None:
        return None
    name, signature, owner = target
    qualified = f"{enclosing_class}.{name}" if enclosing_class else name
    if node.type == "method_definition":
        qualified += _accessor_suffix(node)
    if qualified in seen:
        by_line = f"{qualified}@L{node.start_point[0] + 1}"
        # A third same-named function on one line would repeat the line
        # suffix, so fall back to line and column, which cannot repeat.
        qualified = by_line if by_line not in seen else f"{by_line}C{node.start_point[1]}"
    seen.add(qualified)
    body = signature.child_by_field_name("body")
    params = _extract_parameter_names(signature, source)
    control_flow: list[ControlFlowNode] = []
    if body is not None:
        _walk_cfns(body, file_path, 0, control_flow)
    return FunctionDefNode(
        name=name,
        qualified_name=qualified,
        enclosing_class=enclosing_class,
        source_range=_source_range(owner, file_path),
        ast_hash=hash_ast_sexp(_shape_text(signature)),
        parameter_names=params,
        control_flow=tuple(control_flow),
        statement_count=_count_statements(body) if body is not None else 0,
        identifier_names=_collect_identifiers(body, source) if body is not None else (),
        delegation_kind=(
            _classify_delegation(body, source, params) if body is not None else DelegationKind.NONE
        ),
        silent_handlers=(_silent_handlers(body, source, file_path) if body is not None else ()),
        doc_quality=classify_doc_quality(_leading_doc(node, source), name, params),
    )


def _collect_functions(
    tree: Tree, source: bytes, file_path: str
) -> list[tuple[FunctionDefNode, Node]]:
    """Walk the tree and return each named Function with its node.

    The walk stops at the first named Function on each path and descends
    through everything else. A named function nested in a Function
    therefore belongs to that Function, exactly as an anonymous callback
    does. An anonymous callback or an object literal is not a Function, so
    the walk passes through it: a named function inside an anonymous
    module-level callback, and a method of an object literal, each become
    a Function of their own.
    """
    out: list[tuple[FunctionDefNode, Node]] = []
    seen: set[str] = set()
    stack: list[tuple[Node, str | None]] = [(tree.root_node, None)]
    while stack:
        node, enclosing = stack.pop()
        fn = _build_function(node, source, file_path, enclosing, seen)
        if fn is not None:
            out.append((fn, node))
            continue
        child_scope = enclosing
        if node.type in _CLASS_TYPES:
            name = node.child_by_field_name("name")
            if name is not None:
                child_scope = _text(name, source)
        stack.extend((child, child_scope) for child in reversed(node.children))
    return out


def _collect_classes(
    tree: Tree, source: bytes, file_path: str, functions: tuple[FunctionDefNode, ...]
) -> list[ClassDefNode]:
    """Return each class and abstract class with its method qualified names."""
    methods: dict[str, list[str]] = {}
    for fn in functions:
        if fn.enclosing_class is not None:
            methods.setdefault(fn.enclosing_class, []).append(fn.qualified_name)
    out: list[ClassDefNode] = []
    stack: list[Node] = [tree.root_node]
    while stack:
        node = stack.pop()
        if node.type in _CLASS_TYPES:
            name_node = node.child_by_field_name("name")
            if name_node is not None:
                name = _text(name_node, source)
                out.append(
                    ClassDefNode(
                        name=name,
                        source_range=_source_range(node, file_path),
                        ast_hash=hash_ast_sexp(sexp_text(node)),
                        method_qualified_names=tuple(methods.get(name, ())),
                        doc_quality=classify_doc_quality(_leading_doc(node, source), name, ()),
                    )
                )
        stack.extend(reversed(node.children))
    return out


def _callee_name(func: Node, source: bytes) -> str | None:
    """Return the called name: an identifier, or the property of a member access."""
    if func.type == "identifier":
        return _text(func, source)
    if func.type == "member_expression":
        prop = func.child_by_field_name("property")
        if prop is not None:
            return _text(prop, source)
    return None


def _collect_call_sites(
    tree: Tree, source: bytes, file_path: str, fn_with_nodes: list[tuple[FunctionDefNode, Node]]
) -> list[CallSiteNode]:
    """Return every call site, resolved when its callee is defined in this file.

    Unlike the Python adapter this walks from the tree root, so module-level
    calls are found even when the file defines no Function. A call is
    attributed to the smallest Function whose byte range contains it.
    """
    ranges = [(n.start_byte, n.end_byte, fn.qualified_name) for fn, n in fn_with_nodes]
    top_level = {fn.name for fn, _ in fn_with_nodes if fn.enclosing_class is None}
    class_methods: dict[str, set[str]] = {}
    class_of: dict[str, str | None] = {}
    for fn, _ in fn_with_nodes:
        class_of[fn.qualified_name] = fn.enclosing_class
        if fn.enclosing_class is not None:
            class_methods.setdefault(fn.enclosing_class, set()).add(fn.name)

    out: list[CallSiteNode] = []
    stack: list[Node] = [tree.root_node]
    while stack:
        node = stack.pop()
        stack.extend(reversed(node.children))
        if node.type != "call_expression":
            continue
        func = node.child_by_field_name("function")
        callee = _callee_name(func, source) if func is not None else None
        if callee is None:
            continue
        enclosing = min(
            (r for r in ranges if r[0] <= node.start_byte < r[1]),
            key=lambda r: r[1] - r[0],
            default=None,
        )
        qualified = enclosing[2] if enclosing else None
        owner = class_of.get(qualified) if qualified else None
        resolved = callee in top_level or (
            owner is not None and callee in class_methods.get(owner, set())
        )
        out.append(
            CallSiteNode(
                callee_name=callee,
                source_range=_source_range(node, file_path),
                enclosing_function=qualified,
                is_resolved=resolved,
            )
        )
    return out


class TypeScriptAdapter:
    """tree-sitter-typescript adapter, parameterized by grammar.

    One class backs both registered singletons so ``.ts`` and ``.tsx`` cannot
    drift apart; only the grammar, name and extensions differ. A single
    parser is built per instance and reused, since constructing a parser per
    file costs more than parsing a small file. Serves PZA-FR-4 and PZA-FR-5.
    """

    language: Language = Language.TYPESCRIPT
    """Every result reports TypeScript, including those parsed with the TSX grammar."""

    def __init__(self, name: str, extensions: tuple[str, ...], grammar: object) -> None:
        """Store the grammar `name` and `extensions` and build the parser for `grammar`."""
        self.name = name
        self.extensions = extensions
        self._parser = Parser(TSLanguage(grammar))

    def parse_path(self, path: Path) -> ParseResult:
        """Read and parse `path`; an ``OSError`` becomes an ``IO`` error result.

        Returning an error rather than raising lets the run skip an
        unreadable file and continue. The reading is shared with the
        Python adapter through :func:`read_and_parse`. Serves PZA-FR-4.
        """
        return read_and_parse(path, Language.TYPESCRIPT, self.parse_source)

    def parse_source(self, source: bytes, file_path: str) -> ParseResult:
        """Parse `source`, keeping partial output when syntax errors exist.

        tree-sitter always returns a tree, so the Function, class and call
        walks run on whatever was recovered and a malformed file is scored
        on what parsed. Valid forms the pinned grammar rejects are masked
        first by :func:`_parse_tolerating_grammar_gaps`, so they do not
        appear in ``errors``. Serves PZA-FR-4, PZA-FR-5 and PZA-FR-6.
        """
        tree = _parse_tolerating_grammar_gaps(self._parser, source)
        fn_with_nodes = _collect_functions(tree, source, file_path)
        functions = tuple(fn for fn, _ in fn_with_nodes)
        return ParseResult(
            file_path=file_path,
            language=Language.TYPESCRIPT,
            functions=functions,
            classes=tuple(_collect_classes(tree, source, file_path, functions)),
            call_sites=tuple(_collect_call_sites(tree, source, file_path, fn_with_nodes)),
            errors=tuple(_collect_syntax_errors(tree, file_path)),
            line_count=tree.root_node.end_point[0] + 1,
        )


#: Adapter for ``.ts``, ``.mts`` and ``.cts``; uses the TypeScript grammar.
TYPESCRIPT_ADAPTER = TypeScriptAdapter(
    "typescript", (".ts", ".mts", ".cts"), tsts.language_typescript()
)

#: Adapter for ``.tsx``; uses the TSX grammar so JSX parses.
TSX_ADAPTER = TypeScriptAdapter("tsx", (".tsx",), tsts.language_tsx())
