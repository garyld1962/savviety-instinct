"""Reserved module — see docs/04-architecture-spec.md §2.

Release 3 curator tasks. The skeleton exists so the layering rule
that ``analyze/`` and ``curate/`` never import each other, and talk
only through ``storage/``, is fixed before any curator code lands
(arch §2; MVP boundary in docs/decisions/ADR-002-mvp-boundary.md).
Serves FR-12.
"""
