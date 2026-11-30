"""Shared FunctionDefNode resolution for function-scoped metrics.

Identity is `source_range` plus the function's name and enclosing class.
`ast_hash` is NOT an identity: it is deliberately identifier/literal-blind
(arch §4.2), so two different functions can share a hash — common in
delegation-heavy code where wrappers are shape-identical. Hash-based
lookup returned whichever function matched first, which silently
mis-attributed identifier-dependent metric values (identifier_quality).

Lines alone are not an identity either: two functions that start and end
on the same line share a line span, and a lookup by lines gave both the
first one's metrics. TypeScript makes that ordinary (`const a = () => 1;
const b = (x) => ...` on one line, a one-line `get`/`set` pair, minified
code), and a complex function scored as a trivial one could pass the
`--fail-above` gate. `SourceRange.col_start` closes this: two functions
cannot start at the same line and column, so their ranges differ. Name
and enclosing class are still compared as a cheap guard against a caller
that builds a range without a column. Serves FR-7 and PZA-FR-5.
"""

from __future__ import annotations

from savviety_instinct.core.types import AnalysisContext, Artifact
from savviety_instinct.parse.types import FunctionDefNode


def resolve_function_node(
    metric_id: str, artifact: Artifact, context: AnalysisContext
) -> FunctionDefNode:
    """Return the FunctionDefNode this artifact was built from.

    A function matches when its `source_range`, `name` and
    `enclosing_class` all equal the artifact's `source_range`, `name` and
    `enclosing_scope`, which is how
    :func:`savviety_instinct.analyze.pipeline.build_artifacts` fills those
    fields. The range includes the start column, so functions sharing a
    line still have distinct ranges.

    Raises ValueError if the context has no parse_result, LookupError if no
    function in the parse_result matches the artifact. Serves FR-7 and
    PZA-FR-5.
    """
    if context.parse_result is None:
        raise ValueError(f"{metric_id} requires AnalysisContext.parse_result to be populated.")
    for fn in context.parse_result.functions:
        if (
            fn.source_range == artifact.source_range
            and fn.name == artifact.name
            and fn.enclosing_class == artifact.enclosing_scope
        ):
            return fn
    raise LookupError(
        f"No FunctionDefNode with source_range={artifact.source_range!r}, "
        f"name={artifact.name!r}, enclosing_scope={artifact.enclosing_scope!r} found in "
        f"parse_result.functions (file={context.parse_result.file_path!r})"
    )
