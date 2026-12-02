# ADR-008: Scope Defaults by Repo Type

**Status:** Accepted (locked)
**Source:** `docs/01-locked-decisions.md`, heading "D8. Scope Defaults by Repo Type"

Repos declare their scope explicitly. Default scoping rules:

| Scope value | Cross-project inclusion | Tier 2 promotion eligible | Remote APIs default | Notes |
|---|---|---|---|---|
| `personal` | opt-in (default: false) | yes (default: true) | false | Default for new personal repos |
| `corporate` | never (hard no) | never | false (hard no) | Client repos land here |
| `open-source` | opt-in (default: false) | opt-in (default: false) | opt-in (default: false) | Potentially public analysis data |

**Repos must declare scope.** Missing `scope:` in config is an error, not a default. This forces the decision explicitly rather than letting corporate code silently flow into personal analyses.

**Rationale:** prevents the worst-case data leak by construction. Explicit is better than implicit here.
