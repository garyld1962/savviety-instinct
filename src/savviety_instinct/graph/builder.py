"""Build a CallGraph from a ParseResult.

Arch §5.3 pipeline stage 3. Intra-file only in Slice 2 (Scope Decision #2).
Module-level call sites (enclosing_function is None) are ignored: they have no
caller to attach an edge to and MVP metrics reason about call depth relative to
function definitions. Serves NFR-21.
"""

from __future__ import annotations

from savviety_instinct.graph.types import CallGraph
from savviety_instinct.parse.types import ParseResult


def _name_index(parse_result: ParseResult) -> dict[str, list[str]]:
    """Map each Function's short and qualified name to the qualified names it may mean.

    Indexing the short name lets ``self.do_work()`` (bare ``do_work``)
    resolve to ``Worker.do_work``; indexing the qualified name lets a call
    already written in full resolve to itself. Serves NFR-21.
    """
    index: dict[str, list[str]] = {}
    for fn in parse_result.functions:
        index.setdefault(fn.name, []).append(fn.qualified_name)
        index.setdefault(fn.qualified_name, []).append(fn.qualified_name)
    return index


def build_call_graph(parse_result: ParseResult) -> CallGraph:
    """Return the intra-file call graph for `parse_result`.

    A short name that matches several methods gets an edge to every
    candidate. [inferred] Over-linking was chosen over dropping the call
    because a missing edge hides coupling, while an extra edge only
    overstates it until type-flow resolution narrows the candidates.
    Serves NFR-21.
    """
    g = CallGraph()
    for fn in parse_result.functions:
        g.add_function(
            fn.qualified_name,
            ast_hash=fn.ast_hash,
            file_path=parse_result.file_path,
        )

    name_to_qualified = _name_index(parse_result)
    for call in parse_result.call_sites:
        if call.enclosing_function is None:
            # Module-level call: no caller node to attach an edge to.
            continue
        if not call.is_resolved:
            continue
        targets = name_to_qualified.get(call.callee_name, [])
        # Ambiguous short-name resolution (multiple classes define the same
        # method name) is handled by adding edges to ALL candidates. A later
        # slice with type-flow info will narrow this.
        for target in targets:
            g.add_call(
                caller=call.enclosing_function,
                callee=target,
                is_resolved=True,
            )
    return g
