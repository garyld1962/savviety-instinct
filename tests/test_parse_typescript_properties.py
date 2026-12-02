"""Property tests: renaming TypeScript identifiers leaves every shape metric unchanged.

The shape metrics and ``ast_hash`` are meant to describe a Function's
structure, not its names, so a consistent rename of every ``identifier``
node in a fixture must leave each Function's shape hash, statement count,
cyclomatic, cognitive, npath and max-nesting values exactly as they were.
This mirrors the Python rename property in
``tests/integration/test_shape_invariant_metrics.py`` and runs over the
real ``.ts`` and ``.tsx`` fixtures rather than generated source, because
the fixtures already cover every Function form and control-flow kind the
adapters recognise. The malformed fixture is excluded because its error
recovery may legitimately depend on token text, and the ``.d.ts`` fixture
holds no Function bodies.

The rename is done with tree-sitter on the test side, by byte range,
so the test never relies on the adapter it is checking. Each fresh name
ends in ``_<index>``, which keeps names distinct from one another, from
reserved words and from untouched property names. Serves PZA-FR-5 and
PZA-FR-6.
"""

from __future__ import annotations

import string
from pathlib import Path

import pytest
import tree_sitter_typescript as tsts
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from tree_sitter import Language as TSLanguage
from tree_sitter import Node, Parser

from savviety_instinct.analyze import (
    COGNITIVE_METRIC,
    CYCLOMATIC_METRIC,
    MAX_NESTING_DEPTH_METRIC,
    NPATH_METRIC,
    STATEMENT_COUNT_METRIC,
)
from savviety_instinct.core.types import AnalysisContext, Artifact, ArtifactKind
from savviety_instinct.parse.adapter import get_adapter
from savviety_instinct.parse.types import FunctionDefNode, ParseResult

FIXTURES = Path(__file__).parent / "fixtures" / "typescript"
"""Directory holding the TypeScript and TSX fixtures under test."""

RENAMEABLE = sorted(
    p
    for p in FIXTURES.iterdir()
    if p.suffix in {".ts", ".tsx"} and p.name != "malformed.ts" and not p.name.endswith(".d.ts")
)
"""Every fixture the rename property covers: all ``.ts`` and ``.tsx`` files
except ``malformed.ts`` and declaration files."""

SHAPE_METRICS = (
    STATEMENT_COUNT_METRIC,
    CYCLOMATIC_METRIC,
    COGNITIVE_METRIC,
    NPATH_METRIC,
    MAX_NESTING_DEPTH_METRIC,
)
"""The five Function metrics that read structure only and must survive a rename."""

_GRAMMARS = {
    ".ts": tsts.language_typescript(),
    ".tsx": tsts.language_tsx(),
}
"""tree-sitter grammar per suffix, matching the adapter registered for it."""

_SETTINGS = settings(
    max_examples=25,
    deadline=None,
    suppress_health_check=[HealthCheck.too_slow],
)
"""Hypothesis budget per fixture; each example is one full parse, so it stays small."""


def _identifier_nodes(node: Node) -> list[Node]:
    """Return every ``identifier`` node under `node`, in source order.

    Only plain ``identifier`` nodes are renamed. Property, type and JSX
    attribute names use other node types and stay as written, which is
    still a consistent rename because each local name changes everywhere
    it appears.
    """
    found = [node] if node.type == "identifier" else []
    for child in node.children:
        found.extend(_identifier_nodes(child))
    return found


def _rename(source: bytes, suffix: str, mapping: dict[str, str]) -> bytes:
    """Replace each identifier in `source` using `mapping`, editing from the end.

    Editing back to front keeps earlier byte offsets valid without
    recomputing them after each replacement.
    """
    tree = Parser(TSLanguage(_GRAMMARS[suffix])).parse(source)
    out = bytearray(source)
    for node in reversed(_identifier_nodes(tree.root_node)):
        old = source[node.start_byte : node.end_byte].decode()
        out[node.start_byte : node.end_byte] = mapping[old].encode()
    return bytes(out)


def _identifier_names(source: bytes, suffix: str) -> list[str]:
    """Return the distinct identifier texts in `source`, sorted for stable draws."""
    tree = Parser(TSLanguage(_GRAMMARS[suffix])).parse(source)
    return sorted(
        {source[n.start_byte : n.end_byte].decode() for n in _identifier_nodes(tree.root_node)}
    )


def _shape(result: ParseResult) -> list[tuple[object, ...]]:
    """Return one tuple per Function: its shape hash then each shape metric value.

    Functions are compared by position because their names change under
    the rename; the adapter emits them in source order either way.
    """
    ctx = AnalysisContext(parse_result=result)
    return [
        (fn.ast_hash, *(m.compute(_artifact(fn, result), ctx).value for m in SHAPE_METRICS))
        for fn in result.functions
    ]


def _artifact(fn: FunctionDefNode, result: ParseResult) -> Artifact:
    """Build the FUNCTION artifact the pipeline would build for `fn`."""
    return Artifact(
        ast_hash=fn.ast_hash,
        language=result.language,
        kind=ArtifactKind.FUNCTION,
        name=fn.name,
        enclosing_scope=fn.enclosing_class,
        source_range=fn.source_range,
    )


def test_fixture_set_covers_ts_and_tsx() -> None:
    """Guard the parametrization: the property must run over both grammars."""
    assert {p.suffix for p in RENAMEABLE} == {".ts", ".tsx"}


@pytest.mark.parametrize("fixture", RENAMEABLE, ids=lambda p: p.name)
@given(data=st.data())
@_SETTINGS
def test_rename_leaves_shape_metrics_unchanged(fixture: Path, data: st.DataObject) -> None:
    """Draw a fresh name for every identifier, rename, and compare Function shapes."""
    source = fixture.read_bytes()
    names = _identifier_names(source, fixture.suffix)
    stems = st.text(alphabet=string.ascii_letters, min_size=1, max_size=8)
    mapping = {old: f"{data.draw(stems)}_{i}" for i, old in enumerate(names)}
    renamed = _rename(source, fixture.suffix, mapping)
    assert renamed != source

    adapter = get_adapter(fixture.suffix)
    before = adapter.parse_source(source, str(fixture))
    after = adapter.parse_source(renamed, str(fixture))

    assert before.functions, f"{fixture.name} yielded no Functions"
    assert not after.errors, f"rename produced invalid source:\n{renamed.decode()}"
    assert _shape(after) == _shape(before)
