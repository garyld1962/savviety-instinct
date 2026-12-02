"""Reserved module — see docs/04-architecture-spec.md §2.

Release 3 pattern store. Reserved so the store's source-of-truth
rule (docs/decisions/ADR-004-pattern-store-source-of-truth.md) has a
fixed home; the MVP accumulates observations in ``storage/`` that
this layer will later mine. Serves FR-12.
"""
