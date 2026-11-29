# ADR-002: MVP Boundary

**Status:** Accepted (locked)
**Source:** `docs/01-locked-decisions.md`, heading "D2. MVP Boundary"

**In scope for MVP (Release 1):**

- CLI only (`instinct run`, `instinct report`)
- Local-first execution on a single developer workstation
- Per-project SQLite observation store
- Tree-sitter-based parser for Rust, C# (.NET), TypeScript, Python
- Phase 1 metric suite (control-flow, ravioli, coupling, temporal, composite ranking) — no LLM-backed metrics
- Observation store with artifact deduplication and stability tiering
- Reports: JSON, terminal (rich), HTML single-page
- Git history integration for temporal metrics
- Trend view across runs over time

**Explicitly out of scope for MVP:**

- LLM adjudication of any kind (deferred to Release 2)
- Pattern mining and pattern store (deferred to Release 3)
- Suggestions of any level (deferred to Release 4)
- Patches or code modification
- MCP server
- Claude Code integration
- Remote model dependencies
- Cross-project analysis
- Rollups or retention compression
- Postgres backend (SQLite only in MVP)
- Pattern enforcement or CI gating
- Shared pattern libraries

**Rationale:** the MVP is a useful standalone analyzer. It produces a ranked list and a profile today, accumulates observations that future releases will curate, and has zero external dependencies. Every deferred item is valuable; none is required to prove the core hypothesis that measurement plus accumulation produces a useful trend view for a solo maintainer.
