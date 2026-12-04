"""Normalized AST node types — language-agnostic view of parsed code.

Each `LanguageAdapter` (arch §5.5) maps its language-specific tree-sitter nodes
into these domain-neutral dataclasses. Metrics and graph builders consume these,
not raw tree-sitter nodes, so adding a new language is an adapter-only change.

Slice 2 populated `FunctionDefNode`, `ClassDefNode`, and `CallSiteNode`.
Slice 3 adds `ControlFlowNode` + `FunctionDefNode.control_flow` for
cyclomatic / cognitive / statement_count metric computation.
Serves FR-1 and FR-7.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from savviety_instinct.core.types import Language, SourceRange


class ParseErrorKind(StrEnum):
    """Why a file, or part of it, did not parse cleanly.

    [inferred] ``IO`` is separate from ``SYNTAX`` because an unreadable
    file yields no partial output, while a syntax error still carries
    whatever tree-sitter recovered. ``UNSUPPORTED_CONSTRUCT`` covers
    arch §9's "skip and note" case. Serves FR-5 and NFR-22.
    """

    SYNTAX = "syntax"
    UNSUPPORTED_CONSTRUCT = "unsupported_construct"
    IO = "io"


class DelegationKind(StrEnum):
    """Classification of a function body as a trivial wrapper (Slice 4b).

    Consumed by analyze.metrics.trivial_delegation_ratio. Tight R1 semantics;
    widening happens via coordinated metric_version bump.

    NONE: real-work function, or any body that doesn't match a pattern below.
    RETURN_PASSTHROUGH: body is `return f(args)` where every positional arg is
        a parameter reference in declaration order and every keyword arg is
        `name=name`.
    ASSIGN_DELEGATE: body is `x = f(args); return x` with the same argument rules.
    WRAPPER_NO_TRANSFORM: body is a bare call expression statement (no return,
        no assign) like `f(args)`.

    Serves FR-7 and FR-8.
    """

    NONE = "none"
    RETURN_PASSTHROUGH = "return_passthrough"
    ASSIGN_DELEGATE = "assign_delegate"
    WRAPPER_NO_TRANSFORM = "wrapper_no_transform"


class DocQualityKind(StrEnum):
    """How much a Function's or Class's doc comment tells the reader.

    Three values rather than a boolean, because a doc that only restates
    the symbol's name and parameters (``PARROT``) is no more help than no
    doc, yet it is a different fix: rewrite it rather than write one.
    Computed by :func:`savviety_instinct.parse.doc_quality.classify_doc_quality`
    so both languages share one rule. Serves PZA-FR-7.
    """

    #: The symbol has no doc comment.
    MISSING = "missing"
    #: The doc comment only restates the symbol's name and parameters.
    PARROT = "parrot"
    #: The doc comment says more than the name and parameters do.
    REASONED = "reasoned"


LOGGING_METHOD_NAMES: frozenset[str] = frozenset(
    {"debug", "info", "warning", "warn", "error", "exception", "critical", "fatal", "log"}
)
"""Method names that make a call a logging call in a swallowed handler.

Matched on the method name alone, whatever the receiver (``logger``,
``self.log``, ``this.logger``), because receivers are named freely while
the standard method names are not. Held here so both adapters apply one
list. Serves PZA-FR-7.
"""


class ControlFlowNodeKind(StrEnum):
    """Domain-neutral control-flow constructs.

    Per-language adapters map their native AST node types to these kinds.
    The set is intentionally small and stable — metrics reason about these
    kinds, not tree-sitter node types. New kinds require a coordinated
    metric_version bump. Serves FR-7 and FR-8.
    """

    IF = "if"
    ELIF = "elif"
    ELSE = "else"
    FOR = "for"
    WHILE = "while"
    TRY = "try"
    EXCEPT = "except"
    MATCH = "match"
    CASE = "case"
    TERNARY = "ternary"
    BOOLEAN_SEQUENCE = "boolean_sequence"
    COMPREHENSION = "comprehension"


@dataclass(frozen=True, slots=True)
class ControlFlowNode:
    """A single control-flow point inside a function body.

    Children are nested CFNs (e.g., an `if` inside a `for`). The tree is rooted
    at the function's top-level CFNs (exposed on `FunctionDefNode.control_flow`).
    `nesting_depth` is cached from walk time; 0 means top-level within the
    function body, 1 means inside one control structure, etc. Metrics that need
    their own nesting semantics (cognitive_complexity) recompute via rules
    rather than relying on this cached value — it's informational.
    Serves FR-7.
    """

    kind: ControlFlowNodeKind
    source_range: SourceRange
    nesting_depth: int
    children: tuple[ControlFlowNode, ...] = ()


@dataclass(frozen=True, slots=True)
class ParseError:
    """One problem found while parsing, carried on the result instead of raised.

    Errors are data so a bad file is logged and counted while the run
    continues (arch §9). ``source_range`` is ``None`` for I/O failures,
    which have no location. Serves FR-5 and NFR-10.
    """

    kind: ParseErrorKind
    message: str
    source_range: SourceRange | None


@dataclass(frozen=True, slots=True)
class FunctionDefNode:
    """A callable definition: free function, lambda, or method.

    Every field past ``parameter_names`` has a default so constructors
    written before a slice added that field stay valid. Fields hold
    values precomputed during the parse walk so no metric walks the tree
    again. Serves FR-7.
    """

    name: str
    qualified_name: str
    enclosing_class: str | None
    source_range: SourceRange
    ast_hash: str
    parameter_names: tuple[str, ...]
    # Slice 3: top-level control-flow points in this function's body.
    # Empty tuple for pure straight-line code.
    control_flow: tuple[ControlFlowNode, ...] = ()
    # Slice 3: count of executable statements in the function body.
    # Pre-computed during parse to avoid a second tree walk per metric.
    # Excludes pure declarations, blank lines, comments. See arch §1.5.
    statement_count: int = 0
    # Slice 4a: all identifier occurrences in the function body (INCLUDING
    # duplicates; metric layer dedupes). Does NOT include the function's
    # own name or parameter slot declarations — those live on `name` and
    # `parameter_names`. Parameter references inside the body DO appear
    # (they're body usages, not declarations). Excludes identifiers inside
    # nested function_definition / class_definition / lambda (those belong
    # to the nested scope).
    identifier_names: tuple[str, ...] = ()
    # Slice 4b: triviality classification for trivial_delegation_ratio metric.
    # Defaults to NONE so existing Slice 3/4a tests that construct
    # FunctionDefNode directly don't need to pass this field.
    delegation_kind: DelegationKind = DelegationKind.NONE
    silent_handlers: tuple[SourceRange, ...] = ()
    """Where each handler in this body that swallows the error is, in source order.

    Each range runs from the ``except`` or ``catch`` line to the handler's
    last line, so a report can point at the handler itself (PZA-FR-9).

    A handler counts when it catches every error, neither re-raises,
    throws nor exits, and its body is empty, ``pass``, only logging calls,
    or a return of an empty value. Every TypeScript ``catch`` catches
    every error; a Python ``except`` does when it is bare or names
    ``Exception`` or ``BaseException``. A handler inside a nested function, callback or class defined
    in this body counts here too: both adapters walk every node under the
    body, and nothing under a Function is emitted as a Function of its
    own, so this is the only Function such a handler can reach. Serves
    PZA-FR-7.
    """
    doc_quality: DocQualityKind = DocQualityKind.MISSING
    """The verdict on this Function's docstring or leading doc comment.

    Defaults to ``MISSING`` so constructors written before PZA-FR-7 stay
    valid. Serves PZA-FR-7.
    """

    @property
    def silent_exception_count(self) -> int:
        """Number of handlers in this body that swallow the error.

        Derived from ``silent_handlers`` so the count and the locations
        cannot disagree. Serves PZA-FR-7.
        """
        return len(self.silent_handlers)

    @property
    def is_method(self) -> bool:
        """Derived from `enclosing_class`; avoids the inconsistent-state risk of a
        separate boolean that could disagree with `enclosing_class`.

        Serves FR-7.
        """
        return self.enclosing_class is not None


@dataclass(frozen=True, slots=True)
class ClassDefNode:
    """A class definition and the qualified names of its methods.

    [inferred] Methods are referenced by qualified name rather than
    nested ``FunctionDefNode`` objects so ``ParseResult.functions``
    stays the single flat list that function metrics iterate.
    Serves FR-7.
    """

    name: str
    source_range: SourceRange
    ast_hash: str
    method_qualified_names: tuple[str, ...]
    doc_quality: DocQualityKind = DocQualityKind.MISSING
    """The verdict on this Class's docstring or leading doc comment.

    Defaults to ``MISSING`` so constructors written before PZA-FR-7 stay
    valid. Serves PZA-FR-7.
    """


@dataclass(frozen=True, slots=True)
class CallSiteNode:
    """A single invocation. Intra-file resolution only in Slice 2.

    ``is_resolved`` records whether the callee was found in the same
    file, so graph metrics can report lower confidence for edges they
    cannot follow (arch §9). Serves NFR-21.
    """

    callee_name: str
    source_range: SourceRange
    enclosing_function: str | None
    is_resolved: bool


@dataclass(frozen=True, slots=True)
class ParseResult:
    """Everything one adapter extracted from one file.

    Partial output is kept alongside ``errors`` rather than discarded,
    so a file with a syntax error still contributes what parsed.
    [inferred] Tuples keep the result immutable, so the order the
    adapter emitted is the order every consumer sees. Serves FR-5
    and FR-9.
    """

    file_path: str
    language: Language
    functions: tuple[FunctionDefNode, ...]
    classes: tuple[ClassDefNode, ...]
    call_sites: tuple[CallSiteNode, ...]
    errors: tuple[ParseError, ...] = field(default=())
    # Slice 4b: line count of the parsed source, 1-indexed (last line number).
    # Populated from tree-sitter's root_node.end_point[0] + 1. Used by the
    # pipeline to build MODULE artifact source_ranges without re-reading the file.
    line_count: int = 0

    @property
    def ok(self) -> bool:
        """True iff no errors were encountered during parse.

        Note: a `False` result may still carry partial output in `functions`,
        `classes`, and `call_sites` — tree-sitter extracts what it can even
        when syntax errors are present. Callers that short-circuit on `not ok`
        will drop that partial data silently. Serves FR-5.
        """
        return not self.errors
