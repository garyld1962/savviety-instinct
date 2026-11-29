# ADR-003: Primary User for MVP

**Status:** Accepted (locked)
**Source:** `docs/01-locked-decisions.md`, heading "D3. Primary User for MVP"

**Primary user:** a solo developer or lead maintainer working across multiple personal repositories who wants:

1. A ranked list of high-signal code to inspect
2. A profile showing the shape of trouble (per-unit complexity vs. fragmentation vs. coupling vs. temporal pressure)
3. A trend view over repeated runs

**Explicit non-users in MVP:**
- Teams with shared responsibilities (deferred — shared pattern libraries come in later releases)
- CI systems (deferred — the MVP is interactive)
- AI coding tools consuming patterns (deferred — Release 4+)
- Enterprise compliance auditors (deferred — reporting format for this is out of scope)

**The MVP user role is "consumer of analysis on their own repos," not "curator of shared knowledge."** The curator role belongs to Release 3 when the pattern store exists.
