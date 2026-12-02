"""CallGraph — a thin typed wrapper around networkx.DiGraph.

Arch §5.5. The adjacency store is `networkx` because it gives us path and
centrality algorithms for free (Henry–Kafura, chain-depth-to-effect in later
slices). The wrapper exists because callers shouldn't handle networkx's
stringly-typed attribute bags.

Node attributes: `ast_hash: str`, `file_path: str`.
Edge attributes: none in Slice 2; Slice 3+ may add `is_conditional: bool` etc.
Serves NFR-21.
"""

from __future__ import annotations

import networkx as nx


class CallGraph:
    """Intra-file call graph. One instance per file in Slice 2; project-wide
    composition lands when cross-file resolution arrives (post-MVP).

    Serves NFR-21.
    """

    def __init__(self) -> None:
        self._g: nx.DiGraph = nx.DiGraph()

    def add_function(self, qualified_name: str, *, ast_hash: str, file_path: str) -> None:
        """Add a function node keyed by its qualified name.

        [inferred] Keyed by qualified name, not ``ast_hash``, because shape-
        identical functions share a hash but are distinct call targets.
        Serves NFR-21.
        """
        self._g.add_node(qualified_name, ast_hash=ast_hash, file_path=file_path)

    def add_call(self, caller: str, callee: str, *, is_resolved: bool = True) -> None:
        """Record a call edge. Unresolved callees (those not in the graph) are dropped.

        Scope Decision #2: we do not create `ExternalCallee` placeholder nodes.
        Callers need the ability to look up all calls-originating-from-a-function
        via `callees_of`; keeping the adjacency clean means those callers don't
        have to filter out external nodes. An unknown caller raises, because it
        means the builder skipped ``add_function``. Serves NFR-21.
        """
        if caller not in self._g:
            raise KeyError(f"caller {caller!r} not in graph; add_function() first")
        if not is_resolved or callee not in self._g:
            return
        self._g.add_edge(caller, callee)

    def functions(self) -> tuple[str, ...]:
        """Return every function node, in insertion order.

        [inferred] Insertion order follows the parse walk, so iteration is
        deterministic for a given file. Serves FR-9.
        """
        return tuple(self._g.nodes())

    def edge_count(self) -> int:
        """Return the number of resolved call edges.

        Cast to ``int`` because networkx is untyped. Serves NFR-21.
        """
        return int(self._g.number_of_edges())

    def callees_of(self, qualified_name: str) -> tuple[str, ...]:
        """Return the functions `qualified_name` calls.

        Raises ``KeyError`` for an unknown name instead of returning an
        empty tuple, so a typo is not mistaken for a leaf function.
        Serves NFR-21.
        """
        if qualified_name not in self._g:
            raise KeyError(f"unknown function {qualified_name!r}")
        return tuple(self._g.successors(qualified_name))

    def callers_of(self, qualified_name: str) -> tuple[str, ...]:
        """Return the functions that call `qualified_name`.

        Raises ``KeyError`` for an unknown name, for the same reason as
        :meth:`callees_of`. Serves NFR-21.
        """
        if qualified_name not in self._g:
            raise KeyError(f"unknown function {qualified_name!r}")
        return tuple(self._g.predecessors(qualified_name))

    def as_networkx(self) -> nx.DiGraph:
        """Escape hatch for later slices that need nx algorithms directly.

        Returns the live graph, not a copy, so callers must treat it as
        read-only. Serves NFR-21.
        """
        return self._g
