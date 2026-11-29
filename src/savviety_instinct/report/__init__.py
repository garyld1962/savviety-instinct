"""Reserved module — see docs/04-architecture-spec.md §2.

Report rendering consumes stored observations only and never
computes metrics (arch §5.4), so it sits above ``analyze/`` in the
import hierarchy. Serves FR-20.
"""
