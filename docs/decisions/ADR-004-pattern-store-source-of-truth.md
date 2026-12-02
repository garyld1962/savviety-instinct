# ADR-004: Pattern Store Source of Truth

**Status:** Accepted (locked)
**Source:** `docs/01-locked-decisions.md`, heading "D4. Pattern Store Source of Truth"

**Canonical form:** YAML/Markdown files, version-controlled.

- Project (Tier 1) patterns live in `<repo>/.instinct/patterns/*.yaml`, committed with the code.
- Personal (Tier 2) patterns live in `~/.instinct/patterns/*.yaml`, git-managed separately.
- Global (Tier 3) patterns live in a dedicated `savviety-patterns` repository.

**Derived form:** database rows in the pattern store, indexed for retrieval (structural signatures, embeddings, lifecycle state cache).

**Rebuild rule:** the database representation is fully reconstructable from the files. `instinct rebuild-patterns` is a supported operation.

**Edit rule:** humans edit files; the curator proposes file changes (as PRs or patches) rather than writing directly to the database.

**Deferred to Release 3.** Locked here so the architecture reserves the right shape from day one.

**Rationale:** preserves git-based auditability and human editing ergonomics; the database exists for query performance, not authority.
