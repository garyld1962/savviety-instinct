"""Deterministic AST hashing for artifact identity (arch §4.2, D6).

Produces the `ast_hash` used as the dedup key on `observation_artifacts`. The
hash is computed over a whitespace-normalized s-expression of a tree-sitter
node. Tree-sitter's str(node) output already omits identifier text AND literal
values — emitting only node-type names and field labels — so the AST-shape
identity that D6 requires is delivered by tree-sitter itself. Normalization
here is a belt-and-suspenders whitespace collapse in case sexp formatting ever
varies across grammar versions.

Hasher selection (arch §16.2): `blake3` if importable, else `xxhash`. The
choice is captured at import time in `HASH_ALGORITHM` so `tool_version` /
provenance can record which backend produced a given digest (a future
grammar/hasher bump is a deliberate `metric_version` event).
Serves FR-9 and FR-13.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tree_sitter import Node

try:
    import blake3 as _blake3

    _HASHER = "blake3"
except ImportError:  # pragma: no cover - fallback path
    import xxhash as _xxhash

    _HASHER = "xxhash"

HASH_ALGORITHM: str = _HASHER

_WHITESPACE_RE = re.compile(r"\s+")


def sexp_text(root: Node) -> str:
    """Return the s-expression of `root`, the same text as ``str(root)``.

    ``str(node)`` builds the text with native recursion, one C stack frame
    per tree level, so a function holding one very deep expression (a chain
    of some hundred thousand operators) overflowed the C stack and killed
    the process with SIGSEGV, with no message and no way to catch it. This
    walk moves a tree cursor instead and keeps no stack at all, so depth
    costs nothing.

    The text must stay byte-for-byte what tree-sitter prints, because stored
    ``ast_hash`` values were computed from ``str(node)`` and a different
    text would orphan them. The rules copied from tree-sitter are: only
    named nodes and missing nodes are printed, each child is preceded by a
    space and by ``field: `` when it fills a field, and a node's children
    follow its type inside one pair of parentheses. A childless error or
    missing node has its own spelling (``(UNEXPECTED 'x')``,
    ``(MISSING ";")``), so it is printed by ``str``, which cannot recurse on
    a node with no children.

    `root` must be a named node, which every caller's function or class
    node is. Serves PZA-FR-4 and PZA-FR-5.
    """
    parts: list[str] = []
    cursor = root.walk()
    depth = 0
    while True:
        node = cursor.node
        assert node is not None
        printed = node.is_named or node.is_missing
        leaf_special = node.child_count == 0 and (node.is_missing or node.is_error)
        if printed:
            if depth:
                field = cursor.field_name
                parts.append(f" {field}: " if field else " ")
            parts.append(str(node) if leaf_special else f"({node.type}")
        if cursor.goto_first_child():
            depth += 1
            continue
        if printed and not leaf_special:
            parts.append(")")
        while True:
            if depth == 0:
                return "".join(parts)
            if cursor.goto_next_sibling():
                break
            cursor.goto_parent()
            depth -= 1
            parent = cursor.node
            assert parent is not None
            if parent.is_named:
                parts.append(")")


def normalize_sexp(sexp: str) -> str:
    """Collapse whitespace variance in a tree-sitter s-expression.

    Tree-sitter's str(node) output emits only node-type names and field labels
    — no identifier text, no literal values — so whitespace collapse is the
    only normalization needed. Serves FR-9.
    """
    return _WHITESPACE_RE.sub(" ", sexp).strip()


def hash_ast_sexp(sexp: str) -> str:
    """Hash a tree-sitter s-expression for use as `Artifact.ast_hash`.

    Returns a hex-encoded digest. Length depends on backend (blake3: 64 chars,
    xxhash64: 16 chars) but is stable for a given import session.
    Serves FR-13.
    """
    normalized = normalize_sexp(sexp)
    encoded = normalized.encode("utf-8")
    if _HASHER == "blake3":
        return _blake3.blake3(encoded).hexdigest()
    return _xxhash.xxh64(encoded).hexdigest()
