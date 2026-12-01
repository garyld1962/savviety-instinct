"""Public API for the parse layer.

Arch §5.5. Wrap tree-sitter; expose normalized nodes and per-language adapters.
Callers above this layer see only the normalized node types, never a
raw ``tree_sitter.Node``, which keeps metric code language-neutral.
Serves FR-1.
"""

from __future__ import annotations

from savviety_instinct.parse.adapter import LanguageAdapter, get_adapter, registered_extensions
from savviety_instinct.parse.hashing import HASH_ALGORITHM, hash_ast_sexp
from savviety_instinct.parse.python import PYTHON_ADAPTER
from savviety_instinct.parse.types import (
    CallSiteNode,
    ClassDefNode,
    DocQualityKind,
    FunctionDefNode,
    ParseError,
    ParseErrorKind,
    ParseResult,
)
from savviety_instinct.parse.typescript import TSX_ADAPTER, TYPESCRIPT_ADAPTER

#: The names the parse package exports.
__all__ = [
    "HASH_ALGORITHM",
    "PYTHON_ADAPTER",
    "TSX_ADAPTER",
    "TYPESCRIPT_ADAPTER",
    "CallSiteNode",
    "ClassDefNode",
    "DocQualityKind",
    "FunctionDefNode",
    "LanguageAdapter",
    "ParseError",
    "ParseErrorKind",
    "ParseResult",
    "get_adapter",
    "hash_ast_sexp",
    "registered_extensions",
]
