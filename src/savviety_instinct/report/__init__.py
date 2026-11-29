"""Reports built from analysis output — see docs/04-architecture-spec.md §2.

Report code consumes parse results and metric values and never computes
metrics itself (arch §5.4), so it sits above ``analyze/`` in the import
hierarchy. ``zombie`` scores an Ephemeral Scan held in memory rather
than stored observations, because ``instinct zombie`` stores nothing.
Serves FR-20 and PZA-FR-8.
"""
