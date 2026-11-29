"""Integration: the pipeline scores TypeScript with every metric and leaves Python alone.

Three claims are checked end to end through :func:`run_pipeline`. First,
TypeScript fixtures yield a value from each of the nine registered
metrics, so no metric silently skips the new language. Second, the TSX
fixture parses with no syntax error, which proves ``.tsx`` routes to the
TSX grammar rather than the plain TypeScript one that rejects JSX.
Third, every Python fixture still produces the values it produced on
``master`` before the TypeScript work began.

The Python baseline is held as one SHA-256 digest and row count per
fixture file rather than every value, because the full list runs to
about a thousand rows. A per-file digest still names the file that
changed. The digests were computed on ``master`` at 78edbdd with the
same canonical form as :func:`_digest_rows`; if one changes, re-run that function
on ``master`` and on the branch and diff the rows to find the value.
Serves PZA-FR-3, PZA-FR-5 and PZA-FR-6.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from savviety_instinct.analyze import METRICS_REGISTRY
from savviety_instinct.analyze.pipeline import run_pipeline
from savviety_instinct.config.models import InstinctConfig
from savviety_instinct.core.types import Artifact, ArtifactKind, Language, MetricValue
from savviety_instinct.parse.adapter import get_adapter

FIXTURES = Path(__file__).parent.parent / "fixtures"
"""Root of the shared fixture tree."""

TS_FIXTURES = FIXTURES / "typescript"
"""TypeScript and TSX fixtures written for the adapters."""

PY_FIXTURES = FIXTURES / "python"
"""Python fixtures whose metric values must not move."""

CONFIG = InstinctConfig(scope="personal", suppress=[])
"""A config with no suppressions, so every fixture file is discovered."""

MASTER_PYTHON_DIGESTS: dict[str, tuple[int, str]] = {
    "adversarial/async_generator.py": (
        21,
        "189b5d532010ad7a4fe7fa36a7eb005f95dd99a1961b4421ce2b10c8ae74305b",
    ),
    "adversarial/decorator_stack.py": (
        27,
        "1ec75111dd173bf9e2b5d77a87d95da3d3c9d2e7702c012bab7b2b31bc4abff8",
    ),
    "adversarial/exception_groups.py": (
        15,
        "8f81cd4ec929029b8f973e502c0b4597f5932e8eb3bce9a9a9eca9970fafe00f",
    ),
    "adversarial/generics_pep695.py": (
        27,
        "9e3187a0fcf26822b2a6de587cd5a5367d89451427b427c804b3eedc5bed7a6e",
    ),
    "adversarial/match_statement.py": (
        15,
        "f9a1d43667b598141ac905c5f53ab506f1350bf26036a35dec61dd1e974aa5a3",
    ),
    "adversarial/multi_clause_comp.py": (
        15,
        "5178f440fcd307a3ad26509c722784b715f1129e3d6dd955b26af14093291488",
    ),
    "adversarial/nested_functions.py": (
        15,
        "88459a88db9f0ca977fc865299d520258a62f79143af4ac4238ee918060a4aac",
    ),
    "adversarial/walrus.py": (
        15,
        "d9a974e2b5e01d2cb90ca71edbcdf936278b45646eef9eee3432a46d7f9b6858",
    ),
    "metric_fixtures.py": (
        63,
        "57af111fefa818a3f0fc4293fcc1313395247aa1de66adce6de76d7e011e3170",
    ),
    "modules/at_min_sample.py": (
        123,
        "284fa9807ebad20ed4ffa23a69113bc39f7478a9819615df6e28043807e13bd1",
    ),
    "modules/at_threshold.py": (
        129,
        "77242372c223baa6b271d8d61e4ad02c68cc0cf0f8310df6b428a335c635c4e7",
    ),
    "modules/bimodal.py": (
        51,
        "2eb7ec91777b85fe38c61d32913951083e949db8f3a0192079fdf39ee791c519",
    ),
    "modules/empty.py": (
        3,
        "607cfdfa601e11707aa4c5c9782ef8c679c25cfd1a9c9a226b53a3b38f77c200",
    ),
    "modules/large_sample.py": (
        195,
        "cd8794eb3da35f67b11c8d75064dc787ffee8ddc3d48dd1988d5d86a536fbe97",
    ),
    "modules/real_work.py": (
        33,
        "388a24ec4c44154a1bc76b5c13d43466b30aeb3a2f4af1acb622e782386c7345",
    ),
    "modules/single.py": (
        9,
        "53f0dddb09fe692eb694df5475f869faf8c2b6aa797a14f63956a7aa9c9f0288",
    ),
    "modules/trivial_facade.py": (
        45,
        "2aa2c4e526e1e655d39417303ddbd1a1902d32aa0c9754e9e18baf122acf7c40",
    ),
    "modules/uniform.py": (
        63,
        "c7984495d0b028f5b6dbfbb7d5f2edaacb5effb88ad849d24acbfbb25f0249f6",
    ),
    "nested_control_flow.py": (
        39,
        "933eb39dd71788b095318bbd70255b7ffc779d9ad5b9b6b72589bbce8d804995",
    ),
    "same_shape_different_names.py": (
        15,
        "0a30f3b3668841db95d2d36103071bb12572883779446d5c8c609721ea1d5655",
    ),
    "simple_module.py": (
        15,
        "152ff62cbf72d7d2bffeee5c930e500f95e467014c4d5636a4c6c435c5522ad5",
    ),
    "two_classes_shared_method.py": (
        27,
        "171c38545e13318fd5f7c04a7ad51c162be8724a93d5d83aa202261007eeee7a",
    ),
    "with_class.py": (
        21,
        "080669f8d7ff4f11fb8af202b6d3640a0815a0891b0cbc8639bbb916825ee09e",
    ),
}
"""Row count and SHA-256 of the canonical metric rows per Python fixture, from ``master``.

``syntax_error.py`` is absent because the pipeline skips it on both sides."""


def _row(root: Path, artifact: Artifact, metric: MetricValue) -> tuple[str, str]:
    """Return (fixture path relative to `root`, canonical text of one metric row).

    The module artifact is named by its absolute path, so the relative path
    replaces it to keep the digest independent of the checkout location.
    """
    rel = Path(artifact.source_range.file_path).relative_to(root).as_posix()
    name = rel if artifact.kind is ArtifactKind.MODULE else artifact.name
    line = (
        f"{artifact.kind.value}|{artifact.enclosing_scope}|{name}|"
        f"{artifact.source_range.line_start}|{metric.metric_id}={metric.value!r}"
    )
    return rel, line


def _digest_rows(root: Path) -> dict[str, tuple[int, str]]:
    """Run the pipeline over `root`; return row count and digest per fixture file.

    Rows are hashed in pipeline order, which is deterministic (sorted
    discovery, module first, registry order), so ordering changes also
    show up as a changed digest.
    """
    rows, _ = run_pipeline(root, CONFIG)
    per_file: dict[str, list[str]] = {}
    for artifact, metric in rows:
        rel, line = _row(root, artifact, metric)
        per_file.setdefault(rel, []).append(line)
    return {
        rel: (len(lines), hashlib.sha256("\n".join(lines).encode()).hexdigest())
        for rel, lines in per_file.items()
    }


def test_typescript_fixtures_yield_every_registered_metric() -> None:
    """Every one of the nine metrics produces at least one TypeScript value."""
    assert len(METRICS_REGISTRY) == 9
    rows, summary = run_pipeline(TS_FIXTURES, CONFIG)
    seen = {m.metric_id for artifact, m in rows if artifact.language is Language.TYPESCRIPT}
    assert seen == {m.id for m in METRICS_REGISTRY}
    assert summary.files_parsed >= 6


def test_tsx_fixture_reports_no_syntax_error() -> None:
    """The ``.tsx`` route uses the TSX grammar, so JSX parses cleanly."""
    path = TS_FIXTURES / "component.tsx"
    result = get_adapter(path.suffix).parse_path(path)
    assert result.errors == ()
    assert result.ok
    assert result.functions


def test_tsx_fixture_is_scored_by_the_pipeline() -> None:
    """The pipeline emits rows for the TSX fixture rather than skipping it."""
    path = TS_FIXTURES / "component.tsx"
    rows, summary = run_pipeline(path, CONFIG)
    assert list(rows)
    assert summary.files_parsed == 1
    assert summary.files_skipped == 0


def test_python_fixture_values_match_master() -> None:
    """Adding TypeScript support leaves every Python fixture's metric values unchanged."""
    assert _digest_rows(PY_FIXTURES) == MASTER_PYTHON_DIGESTS
