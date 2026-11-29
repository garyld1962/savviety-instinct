# ADR-007: Retention Defaults

**Status:** Accepted (locked)
**Source:** `docs/01-locked-decisions.md`, heading "D7. Retention Defaults"

**MVP retention:**

- `run_observations` (link rows): **180 days**, then deleted
- `observation_artifacts` (the unique-shape rows): **kept while referenced** by any `run_observations` or `pattern_evidence` row
- `llm_verdicts`: **kept while the artifact exists** (deferred — Release 2)
- `pattern_evidence`: **indefinite** (deferred — Release 3)

**Explicitly NOT in MVP:** monthly rollups, time-series compression, cold-storage tiers. All deferred to a later release. If long-term trends are needed before rollups exist, the raw 180-day window plus artifact history is sufficient for the first 6 months of use.

**Rationale:** rollups require their own task implementation and schema. Defer them rather than committing to a half-built version. 180 days covers repeat-run trend analysis across ~2 quarters, which meets the MVP success criteria.
