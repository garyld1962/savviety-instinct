# ADR-006: LLM Verdict Cache Key

**Status:** Accepted (locked)
**Source:** `docs/01-locked-decisions.md`, heading "D6. LLM Verdict Cache Key"

**Cache key composition:**

```
cache_key = hash(
  artifact_ast_hash,     # the function's AST shape
  context_hash,          # see below
  model_id,              # e.g., "qwen2.5-coder-7b-mlx-q4"
  prompt_hash,           # hash of the prompt template + parameters
  metric_version         # the metric formula version
)
```

**`context_hash` composition:**

```
context_hash = hash(
  language,
  enclosing_signature,           # e.g., class name + interfaces, module name
  import_set_normalized,         # sorted list of imports used in the artifact
  framework_indicators,          # detected framework: "aspnetcore", "nextjs", etc.
  caller_signature_set,          # signatures of immediate callers (not bodies)
  callee_signature_set           # signatures of immediate callees (not bodies)
)
```

**Rationale:** the same AST shape can behave very differently depending on surrounding context. Caching on AST alone produces fast wrong answers. Caching on AST + context produces fast right answers; cache hit rate drops somewhat but correctness is preserved.

**Deferred to Release 2.** Locked now so the MVP schema reserves the column.
