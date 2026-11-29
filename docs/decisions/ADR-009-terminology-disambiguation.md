# ADR-009: Terminology Disambiguation

**Status:** Accepted (locked)
**Source:** `docs/01-locked-decisions.md`, heading "D9. Terminology Disambiguation"

Three concepts were previously all called "tiers." Rename permanently:

| Old | New | Applies to |
|---|---|---|
| LLM Tier 1 / 2 / 3 | **Analysis Stages:** Metric, Triage, Deep Read | How heavily the LLM is used on a given candidate |
| Pattern Tier 1 / 2 / 3 | **Pattern Scopes:** Project, Personal, Global | What breadth of code a pattern applies to |
| Suggest levels 0–3 | **Assist Levels:** Observe, Suggest, Patch-Assist, Apply | How actively the tool modifies code |

"Stages" reflect sequential processing. "Scopes" reflect breadth. "Levels" reflect increasing assertiveness. Each term now points at exactly one concept.
