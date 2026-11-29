# ADR-005: Privacy and Network Policy

**Status:** Accepted (locked)
**Source:** `docs/01-locked-decisions.md`, heading "D5. Privacy and Network Policy"

**Default mode:** local-only. Instinct performs zero outbound network calls by default.

**Opt-in for remote APIs:** per-repo configuration in `.instinct/config.yaml` with an explicit `remote_apis_allowed: true` flag. Absent or false = no outbound traffic.

**Corporate-repo guarantees:**
- Cross-project promotion (Release 4+) is disabled by default when a repo is marked `scope: corporate`.
- Tier 2 personal pattern mining excludes corporate repos unless explicitly enabled.
- A corporate repo's observation data never appears in cross-project analyses without explicit `include_in_cross_project: true`.

**Declared in `.instinct/config.yaml`:**

```yaml
scope: personal | corporate | open-source
remote_apis_allowed: false
include_in_cross_project: false
llm_backend: local | ollama | anthropic | disabled
```

**Rationale:** Client work must never leak into the personal pattern library or out to remote APIs. This is a hard product requirement, not an operational preference.
