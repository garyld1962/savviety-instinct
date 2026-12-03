# Ubiquitous Language

Derived from `ONTOLOGY.md` — regenerated, never hand-edited.

## Scanned code

| Term | Definition | Aliases to avoid |
|------|-----------|-----------------|
| **Source File** | One file read by a scan and parsed by exactly one Language Adapter, identified by its path relative to the scan root with forward slashes. | module (as a package or directory), tracked file |
| **Language** | The programming language a Language Adapter reports for a Source File, identified by its key, `python` or `typescript`. | tsx (as a language), rust, csharp |
| **Language Adapter** | The parser for one grammar, which claims one or more file extensions and reports exactly one Language, identified by its grammar name: `python`, `typescript` or `tsx`. | language, AdapterRegistry (as a second registry) |
| **Function** | A named callable defined in exactly one Source File, including methods, generators and named arrow or function expressions, identified by Source File + start line + qualified name. | anonymous callback, lambda, shape hash (as identity) |
| **Class** | A class or abstract class defined in exactly one Source File, with zero or more Functions as methods, identified by Source File + start line + qualified name. | — |
| **Structural Clone Group** | Two or more Functions in one Language that share a shape hash and each have at least 5 statements, identified by Language + shape hash. | duplicate text, copy (when meaning identical text) |

## Scan and report

| Term | Definition | Aliases to avoid |
|------|-----------|-----------------|
| **Ephemeral Scan** | One in-memory pass over the Source Files under a scan root that stores nothing, identified by its inputs: scan root + language filter + tool version, with no id and no timestamp. | run, stored run |
| **Zombie Index** | The whole number from 0 to 100 that an Ephemeral Scan produces from five Sub-scores, identified by the Ephemeral Scan that produced it, with at most one per scan. | attention priority, rank, Orphan Code score |
| **Hotspot** | An entry in a scan's ranked list that points at exactly one Function or Class tripping at least one signal, identified by that Function or Class within one scan. | a new kind of symbol |

## Deferred terms

| Term | Definition | Aliases to avoid |
|------|-----------|-----------------|
| **Run**, **Observation Artifact**, **Run Observation** | *(deferred — when zombie trends over time, or `instinct report --zombie`, enter scope)* Stored records of `instinct run`. | Ephemeral Scan |
| **Ranking**, **Run Profile** | *(deferred — when Slice 6 ranking and profile writes enter scope)* Stored ranking and profile records. | Hotspot, Zombie Index |
| **LLM Verdict**, **Pattern**, **Pattern Evidence** | *(deferred — when LLM assist enters scope)* Reserved stored records. | — |
| **JavaScript Source File** | *(deferred — when a target repo's JavaScript must be scored, `--include-js`)* A `.js` or `.jsx` file. | Source File |
| **Anonymous callback as Function** | *(deferred — when callback-heavy TypeScript shows missed hotspots)* An unnamed arrow function or callback treated as its own Function. | Function |

## Defined terms and value domains

- **Zombie Code** is live code that runs while nobody understands why it is structured as it is. Never "Orphan Code".
- **Swallowed Pulse** is an exception handler counted by a Function's swallowed-exception count.
- **Parrot Docstring** is a doc comment classified `PARROT`.
- **Sub-score** has five fixed kinds. **Severity Band** has four fixed bands. Doc quality has three kinds. Delegation kind has four kinds.

## Relationships

- A **Source File** is parsed by exactly one **Language Adapter** (mandatory: Source File→Language Adapter; unique: file extension→Language Adapter)
- A **Language Adapter** claims one or more file extensions (value domain: python {.py}; typescript {.ts, .mts, .cts}; tsx {.tsx})
- A **Language Adapter** reports exactly one **Language** (mandatory: Language Adapter→Language; value domain: python→python, typescript→typescript, tsx→typescript)
- A **Function** is defined in exactly one **Source File** (mandatory: Function→Source File; unique: Source File, start line, qualified name)
- A **Class** is defined in exactly one **Source File** (mandatory: Class→Source File; unique: Source File, start line, qualified name)
- A **Class** has zero or more **Functions** as methods ([unconstrained])
- A **Function** has exactly one shape hash (mandatory; not unique across Functions; unchanged by identifier renaming)
- A **Function** has a swallowed-exception count (value domain: whole number ≥ 0; counts handlers that catch every error (any TypeScript `catch`; a Python `except` that is bare or names `Exception` or `BaseException`) and whose body does not re-raise, throw or exit and is empty, `pass`, log-only, or returns an empty value; excludes handlers in nested functions)
- A **Function** or **Class** has exactly one doc quality (mandatory; value domain: MISSING, PARROT, REASONED; PARROT at ≥ 70% name overlap; a requirement or ADR citation forces REASONED)
- A **Function** has exactly one delegation kind (value domain: none, return_passthrough, assign_delegate, wrapper_no_transform)
- A **Structural Clone Group** contains two or more **Functions** (value domain: members ≥ 2, each with statement count ≥ 5; mandatory: same Language and same shape hash)
- A **Function** belongs to at most one **Structural Clone Group** (unique: Function→Structural Clone Group)
- An **Ephemeral Scan** covers exactly one scan root, one language filter and one tool version (mandatory: all three)
- An **Ephemeral Scan** reads zero or more **Source Files** (value domain: extensions .py, .ts, .mts, .cts, .tsx under the scan root)
- An **Ephemeral Scan** skips vendor and generated paths (value domain: node_modules/, .next/, dist/, build/, .venv/, *.d.ts) — validation rule, not structure
- An **Ephemeral Scan** produces at most one **Zombie Index** (unique: Ephemeral Scan→Zombie Index; present exactly when at least one Function is scored)
- A **Zombie Index** has exactly one value (mandatory; value domain: whole number 0–100)
- A **Zombie Index** falls in exactly one **Severity Band** (mandatory; value domain: HEALTHY 0–19, DRIFTING 20–44, INFECTED 45–69, CRITICAL 70–100)
- A **Zombie Index** is the weighted sum of exactly five **Sub-scores** (value domain: weights 25, 25, 20, 15, 15 totalling 100; each Sub-score in 0–1, equal to min(1, share ÷ ceiling) with ceilings 10%, 10%, 20%, 100%, 50%)
- An **Ephemeral Scan** with the same inputs and the same Source File contents produces the same output (mandatory: byte-identical)
- An **Ephemeral Scan** lists zero or more **Hotspots** (value domain: count ≤ `--top`; ordered by signals tripped, cognitive complexity, file path, line, qualified name)
- A **Hotspot** points at exactly one **Function** or **Class** (mandatory; unique: at most one Hotspot per symbol per scan; value domain: signals tripped ≥ 1)
- An **Ephemeral Scan** makes no network call ([unconstrained]) — validation rule, not structure
- An **Ephemeral Scan** writes no file under its scan root ([unconstrained]) — validation rule, not structure
- A **Zombie Index** above the `--fail-above` threshold fails the command; so does a missing index when the threshold is given (value domain: threshold whole number 0–100) — validation rule, not structure
- The **Zombie Index** of Instinct's own `src/` is at most 19 (value domain: 0–19) — validation rule, not structure
- *(deferred — when a metric uses inheritance)* Base classes of a **Class**
- *(deferred — when stdout redirection is not enough)* A scan's output file (`--output`)
- *(deferred — when scan results are stored)* Correction vs supersession on any scan fact
- *(deferred — when stored runs enter the UoD)* `RunStatus` and `stability_tier` lifecycles
- **Run**, **Observation Artifact**, **Run Observation**, **Ranking**, **Run Profile**, **LLM Verdict**, **Pattern** and **Pattern Evidence** are deferred and have no fact types in this ontology.

## Example dialogue

> **Dev:** "A `.tsx` file goes through the `tsx` **Language Adapter**. Does the report list its **Language** as `tsx`?"
> **Domain expert:** "No. `tsx` is an adapter, not a **Language**. The **Language** is `typescript`, so a **Function** copied from a `.ts` file into a `.tsx` file lands in the same **Structural Clone Group**."

> **Dev:** "Two **Functions** have the same shape hash. Are they the same **Function**?"
> **Domain expert:** "No. A **Function** is one definition at one place: **Source File**, start line and qualified name. The shape hash only says they look alike, which is what makes them a clone group if each has 5 or more statements."

> **Dev:** "The ravioli sub-score talks about modules. Is that a package?"
> **Domain expert:** "It's one **Source File**. 'Module' is only a synonym here, in both languages."

> **Dev:** "CI ran `instinct zombie` with `--fail-above 19` on a mistyped path and found nothing. Is that a **Zombie Index** of 0?"
> **Domain expert:** "There is no **Zombie Index** at all when no **Function** is scored, and with the threshold given the command fails. An **Ephemeral Scan** that read nothing must not pass as HEALTHY."

> **Dev:** "Can I compare this scan's index with last month's **Run**?"
> **Domain expert:** "Not in this release. An **Ephemeral Scan** stores nothing and has no timestamp. A stored **Run** is a different thing, and zombie results over runs are deferred."

## Flagged ambiguities

- "module" could mean a file or a package — resolved: it is a synonym for one **Source File**.
- "tsx" could mean a language or a grammar — resolved: it is a **Language Adapter**; the **Language** is `typescript`. The code's `rust` and `csharp` languages have no adapter and are outside this release.
- "registry" could mean the existing lookup or a new class — resolved: the one lookup in `parse/adapter.py`.
- "function" could include anonymous callbacks — resolved: a **Function** is named; the shape hash is an attribute, never its identity.
- "clone" could mean same text or same shape — resolved: same shape, with identifier names ignored.
- "scan" and "run" — resolved: an **Ephemeral Scan** stores nothing; a stored run is outside the UoD.
- "Zombie Index" versus stored `attention_priority` and `rank` — resolved: distinct; the stored ones are outside the UoD. "Zombie Code" is never "Orphan Code".
- "hotspot" — resolved: a list entry pointing at a symbol, not a new kind of symbol.
- "artifact" means one occurrence in `core.Artifact` and one shape in `observation_artifacts` — *(deferred — when stored runs enter the UoD)*.
