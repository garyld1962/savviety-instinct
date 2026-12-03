# Ontology: polyglot-zombie-alignment
mode: feature
extends: none
scope: Source File, Language, Language Adapter, Function, Class, Structural Clone Group, Ephemeral Scan, Zombie Index, Hotspot
uod: Representable: source files under one scan root, the language and adapter of each, the functions and classes they define with shape hash, swallowed-exception count and doc quality, clone groups of same-shape functions, and one in-memory scan with its Zombie Index, sub-scores, severity band and hotspots. / Not representable this release: saved runs, stored observations, rankings, profiles and any result over time; JavaScript files; dead or unreachable code; base classes; anonymous callbacks as functions; LLM verdicts and patterns; when a scan happened.
seeded-from-code: yes @ 78edbdd
thesis: Instinct is a local-first X-ray for Zombie Code across Python and TypeScript/TSX codebases.
status: settled 37 · deferred 10 · unknown 0 · mandatory core: complete

Sources: `interview` is an answer given on 2026-11-29. `interview (seed)` is a statement in `./seed.md`, written by the owner and not contradicted in the interview. `code:` rows give supporting evidence only.

## Entity Types
| Entity | Reference scheme | Homonym resolution | Status | Source |
|---|---|---|---|---|
| **Source File** | Path relative to the scan root, forward slashes | "Module" is a synonym: one file, not a package or directory (code:src/savviety_instinct/analyze/pipeline.py:76). | settled | interview |
| **Language** | Key: `python` or `typescript` | TSX is not a Language; it is a grammar of `typescript`. The code enum's `rust` and `csharp` have no adapter and are outside this release (code:src/savviety_instinct/core/types.py:18). | settled | interview |
| **Language Adapter** | Grammar name: `python`, `typescript` or `tsx` | Distinct from Language: two adapters report `typescript`. "Registry" means the one lookup in `parse/adapter.py`, not a second class (code:src/savviety_instinct/parse/adapter.py:33). | settled | interview |
| **Function** | Source File + start line + qualified name | Includes methods, generators and named arrow or function expressions. Excludes anonymous callbacks. The shape hash (`ast_hash`) is an attribute, never the identity. | settled | interview |
| **Class** | Source File + start line + qualified name | Includes abstract classes. Carries no base classes this release. | settled | interview |
| **Structural Clone Group** | Language + shape hash | "Clone" means same shape, not same text; identifier names are ignored. | settled | interview |
| **Ephemeral Scan** | Its inputs: scan root + language filter + tool version. No id, no timestamp. | Distinct from a stored "run" (`instinct run`, the `runs` table), which is outside the UoD. | settled | interview |
| **Zombie Index** | The Ephemeral Scan that produced it (at most one per scan) | Distinct from `attention_priority` and `rank` in stored rankings, which are outside the UoD. "Zombie Code" is never "Orphan Code". | settled | interview |
| **Hotspot** | The Function or Class it points at, within one scan | A Hotspot is a list entry, not a new kind of symbol. | settled | interview |

Value domains named in requirements, not entities: **Sub-score** (five fixed kinds), **Severity Band** (four fixed bands), doc quality (three kinds), delegation kind (four kinds).

Defined terms: **Zombie Code** is live code that runs while nobody understands why it is structured as it is. **Swallowed Pulse** is an exception handler counted by F8. **Parrot Docstring** is a doc comment classified `PARROT` by F9.

## Fact Types
| # | Verbalized fact type | Constraints | Modality | Status | Source |
|---|---|---|---|---|---|
| F1 | A **Source File** is parsed by exactly one **Language Adapter** | mandatory: Source File→Language Adapter; unique: file extension→Language Adapter | alethic | settled | interview |
| F2 | A **Language Adapter** claims one or more file extensions | value domain: python {.py}; typescript {.ts, .mts, .cts}; tsx {.tsx} | alethic | settled | interview |
| F3 | A **Language Adapter** reports exactly one **Language** | mandatory: Language Adapter→Language; value domain: python→python, typescript→typescript, tsx→typescript | alethic | settled | interview |
| F4 | A **Function** is defined in exactly one **Source File** | mandatory: Function→Source File; unique: (Source File, start line, qualified name) | alethic | settled | interview |
| F5 | A **Class** is defined in exactly one **Source File** | mandatory: Class→Source File; unique: (Source File, start line, qualified name) | alethic | settled | interview |
| F6 | A **Class** has zero or more **Functions** as methods | [unconstrained] | alethic | settled | interview |
| F7 | A **Function** has exactly one shape hash | mandatory: Function→shape hash; not unique across Functions; unchanged by identifier renaming | alethic | settled | interview (seed) |
| F8 | A **Function** has a swallowed-exception count | value domain: whole number ≥ 0; counts handlers that catch every error (any TypeScript `catch`; a Python `except` that is bare or names `Exception` or `BaseException`) and whose body does not re-raise, throw or exit and is empty, `pass`, log-only, or returns an empty value; excludes handlers in nested functions | alethic | settled | interview |
| F9 | A **Function** or **Class** has exactly one doc quality | mandatory; value domain: MISSING, PARROT, REASONED; PARROT when ≥ 70% of non-stopword words repeat symbol or parameter names; a requirement or ADR citation forces REASONED | alethic | settled | interview |
| F10 | A **Function** has exactly one delegation kind | value domain: none, return_passthrough, assign_delegate, wrapper_no_transform | alethic | settled | interview (seed); code:src/savviety_instinct/parse/types.py:26 |
| F11 | A **Structural Clone Group** contains two or more **Functions** | value domain: members ≥ 2, each with statement count ≥ 5; mandatory: same Language and same shape hash | alethic | settled | interview |
| F12 | A **Function** belongs to at most one **Structural Clone Group** | unique: Function→Structural Clone Group | alethic | settled | interview |
| F13 | An **Ephemeral Scan** covers exactly one scan root, one language filter and one tool version | mandatory: all three | alethic | settled | interview |
| F14 | An **Ephemeral Scan** reads zero or more **Source Files** | value domain: extensions .py, .ts, .mts, .cts, .tsx under the scan root | alethic | settled | interview |
| F15 | An **Ephemeral Scan** skips vendor and generated paths | value domain: node_modules/, .next/, dist/, build/, .venv/, *.d.ts | deontic | settled | interview |
| F16 | An **Ephemeral Scan** produces at most one **Zombie Index** | unique: Ephemeral Scan→Zombie Index; present exactly when at least one Function is scored | alethic | settled | interview |
| F17 | A **Zombie Index** has exactly one value | mandatory; value domain: whole number 0–100 | alethic | settled | interview (seed) |
| F18 | A **Zombie Index** falls in exactly one **Severity Band** | mandatory; value domain: HEALTHY 0–19, DRIFTING 20–44, INFECTED 45–69, CRITICAL 70–100 | alethic | settled | interview (seed) |
| F19 | A **Zombie Index** is the weighted sum of exactly five **Sub-scores** | value domain: weights 25, 25, 20, 15, 15 totalling 100; each Sub-score in 0–1, equal to min(1, share ÷ ceiling) with ceilings 10%, 10%, 20%, 100%, 50% | alethic | settled | interview |
| F20 | An **Ephemeral Scan** with the same inputs and the same Source File contents produces the same output | mandatory: byte-identical | alethic | settled | interview |
| F21 | An **Ephemeral Scan** lists zero or more **Hotspots** | value domain: count ≤ `--top`; ordered by signals tripped, cognitive complexity, file path, line, qualified name | alethic | settled | interview |
| F22 | A **Hotspot** points at exactly one **Function** or **Class** | mandatory; unique: at most one Hotspot per symbol per scan; value domain: signals tripped ≥ 1 | alethic | settled | interview |
| F23 | An **Ephemeral Scan** makes no network call | [unconstrained] | deontic | settled | interview |
| F24 | An **Ephemeral Scan** writes no file under its scan root | [unconstrained] | deontic | settled | interview |
| F25 | A **Zombie Index** above the `--fail-above` threshold fails the command; so does a missing index when the threshold is given | value domain: threshold whole number 0–100 | deontic | settled | interview |
| F26 | The **Zombie Index** of Instinct's own `src/` is at most 19 | value domain: 0–19 | deontic | settled | interview (seed) |

## Lifecycles

No entity in this release's UoD has a lifecycle. An Ephemeral Scan is a single computation with no stored state, and Severity Band is a value domain derived from the index, not a state an index moves through. The stored lifecycles found in code (`RunStatus`, `stability_tier`) belong to deferred entities.

## Temporality
| Fact / attribute | Instant or interval | Correction vs supersession distinguishable | Status |
|---|---|---|---|
| Every fact of an Ephemeral Scan (F1–F26) | Instant: true of the files as read during the scan | Not applicable; nothing is stored | settled |
| Historisation | Out of scope this release: no scan records when it ran, and no result is kept | Deferred with stored runs | settled |

## Deferred (with re-entry condition)
| Item | Category | Re-entry condition |
|---|---|---|
| Run, Observation Artifact, Run Observation and their fact types (code:src/savviety_instinct/storage/migrations/versions/001_initial_schema.py:28) | Entity types | When zombie trends over time, or `instinct report --zombie`, enter scope |
| Ranking, Run Profile | Entity types | When Slice 6 ranking and profile writes enter scope |
| LLM Verdict, Pattern, Pattern Evidence | Entity types | When LLM assist enters scope |
| "Artifact" meaning one occurrence in `core.Artifact` and one shape in `observation_artifacts` | Homonyms/synonyms | When stored runs enter the UoD |
| `RunStatus` and `stability_tier` lifecycles, including the missing exit for `dormant` | Lifecycle totality | When stored runs enter the UoD |
| Base classes of a Class | Fact types | When a metric uses inheritance |
| JavaScript Source Files (`.js`, `.jsx`) | Entity types | When a target repo's JavaScript must be scored (`--include-js`) |
| Anonymous callbacks as Functions | Entity types | When callback-heavy TypeScript shows missed hotspots |
| Correction vs supersession on any scan fact | Temporality | When scan results are stored |
| A scan's output file (`--output`) | Fact types | When stdout redirection is not enough |

## Unknown
| Item | Category | Why unknown |
|---|---|---|

## Extension Log
| Date | Change | Class | Result |
|---|---|---|---|
| 2026-11-29 | First ontology for this repo: nine entities, F1–F26 | addition | appended |
