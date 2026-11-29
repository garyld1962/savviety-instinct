"""Core domain types — pure, no I/O.

``core`` is the bottom of the import hierarchy and imports no other
internal module (arch §2, §5.1), so every layer can depend on these
types without creating a cycle. Serves FR-7.
"""

from savviety_instinct.core.types import (
    AnalysisContext,
    Artifact,
    ArtifactKind,
    Confidence,
    InputKind,
    Language,
    Metric,
    MetricValue,
    SourceRange,
)

__all__ = [
    "AnalysisContext",
    "Artifact",
    "ArtifactKind",
    "Confidence",
    "InputKind",
    "Language",
    "Metric",
    "MetricValue",
    "SourceRange",
]
