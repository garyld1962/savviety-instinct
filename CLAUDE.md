# Savviety Instinct — Repository Delivery Contract

Local-first, zero-network static-analysis CLI that measures structural comprehension risk, cognitive opacity, ravioli fragmentation, and Zombie Code signatures across Python and TypeScript/TSX codebases.

## Architectural Ground Rules

- **Zero Network Calls (`PZA-FR-13`):** Runtime code in `src/savviety_instinct/` must never import `httpx`, `requests`, `urllib.request`, `aiohttp`, or open outbound sockets. Enforced mechanically by `tests/test_no_network.py`.
- **Language-Neutral Analysis Boundary (`PZA-FR-5`):** Metric calculators in `analyze/metrics/` and report aggregators in `report/` operate strictly on `ParseResult`, `FunctionDefNode`, `ClassDefNode`, and `ControlFlowNode` — never on raw `tree_sitter.Node` trees.
- **Python Tooling:** Always use `uv` (`uv sync`, `uv run`) for environment management, dependency resolution, and command execution.
- **Documentation Standard (`PZA-FR-2`):** Every module, public class, dataclass, protocol, and function in `src/savviety_instinct/` must carry PEP 257 docstrings explaining design reasoning ("why", invariants, tradeoffs) and citing `Serves PZA-FR-<n>`. Any reasoning retrofitted onto pre-existing Slice 1–4b modules without an explicit prior ADR in `docs/01-locked-decisions.md` must carry the `[inferred]` marker.

## Commands
lint: uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy src
build: uv build
test: uv run pytest
runtime_probes:
  - uv run python -c "import tree_sitter, tree_sitter_python, tree_sitter_typescript; from tree_sitter import Language, Parser; Parser(Language(tree_sitter_python.language())); Parser(Language(tree_sitter_typescript.language_typescript())); Parser(Language(tree_sitter_typescript.language_tsx()))"
  - uv run instinct --version
default_branch: master
package_manager: uv
minimum_grade: senior
adversarial_review: on
adversarial_triggers:
  - src/savviety_instinct/parse/**
  - src/savviety_instinct/report/**
  - src/savviety_instinct/storage/migrations/**
fix_cycle_limit:
  per_finding: 3
  per_run: 20