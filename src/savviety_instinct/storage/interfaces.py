"""Storage layer Protocols — the only module that knows about SQL.

Arch spec §5.2. Concrete SQLAlchemy implementation lands in Slice 2+.
Slice 1 defines the Protocols + data types so higher layers can depend on
interfaces, not implementations.

Higher layers import these Protocols, never the SQLAlchemy store,
so all database access stays inside ``storage/`` (arch §2).
Serves FR-12.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol, runtime_checkable

from savviety_instinct.core.types import Artifact, MetricValue

RunId = int
ArtifactId = int


class RunStatus(StrEnum):
    """Lifecycle state of one ``runs`` row.

    [inferred] ``RUNNING`` is written at start, so a crashed run stays visible as
    unfinished instead of looking complete. Serves FR-12.
    """

    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class RepoFingerprintSource(StrEnum):
    """Three derivation tiers per D10. Populated on `runs.repo_fingerprint_source`.

    Serves FR-12.
    """

    FIRST_COMMIT = "first_commit"
    ORIGIN_URL = "origin_url"
    SYNTHETIC = "synthetic"


class ProfileStatus(StrEnum):
    """Status band of one profile axis.

    [inferred] Three named bands rather than a raw percentile, so
    reports can colour and sort axes without each renderer choosing its
    own cut-offs. Serves FR-19.
    """

    NORMAL = "normal"
    WATCH = "watch"
    ELEVATED = "elevated"


@dataclass(frozen=True, slots=True)
class RunMeta:
    """Provenance captured when a run begins (arch §4.3).

    Holds every input needed to explain a changed result later: config
    hash, tool version, combined metric version and commit. Serves FR-8
    and FR-12.
    """

    repo_fingerprint: str
    repo_fingerprint_source: RepoFingerprintSource
    started_at: datetime
    commit_sha: str | None
    branch: str | None
    config_hash: str
    tool_version: str
    metric_version: str
    notes: str | None = None


@dataclass(frozen=True, slots=True)
class FileLocation:
    """Where one artifact occurrence sits in this run.

    Kept apart from the deduplicated artifact row because location is
    per-occurrence. ``context_hash`` is stored now so R2 can key LLM
    verdicts without a schema change (arch §4.2). Serves FR-13.
    """

    file_path: str
    line_start: int
    line_end: int
    symbol_name: str
    enclosing_scope: str | None
    context_hash: str  # D6 forward-compat: dedicated column on run_observations


@dataclass(frozen=True, slots=True)
class Ranking:
    """One occurrence's ``attention_priority`` and rank in a run.

    [inferred] ``contributing_metrics_json`` keeps the inputs beside the score so
    a report can explain the rank. Serves FR-18.
    """

    run_observation_id: int
    attention_priority: float
    rank: int
    contributing_metrics_json: str


@dataclass(frozen=True, slots=True)
class ProfileAxis:
    """Percentile summary of one metric axis across a run.

    [inferred] Percentiles are optional because a small sample may not support
    them; ``sample_size`` travels with them so readers can judge.
    Serves FR-19.
    """

    name: str
    p50: float | None
    p90: float | None
    p95: float | None
    p99: float | None
    status: ProfileStatus
    sample_size: int


@dataclass(frozen=True, slots=True)
class Profile:
    """The multi-axis codebase profile for one run, keyed by axis name.

    Serves FR-19.
    """

    axes: Mapping[str, ProfileAxis]


@dataclass(frozen=True, slots=True)
class Run:
    """A stored run with its metadata and terminal state.

    ``completed_at`` is ``None`` while the run is still ``RUNNING``.
    Serves FR-12.
    """

    id: int
    meta: RunMeta
    completed_at: datetime | None
    status: RunStatus


@dataclass(frozen=True, slots=True)
class Observation:
    """One sighting of an artifact in one run.

    [inferred] The link between a run and a deduplicated artifact; it is
    the row that retention trims. Serves FR-12 and FR-15.
    """

    run_id: int
    artifact_id: int
    file_location: FileLocation


@dataclass(frozen=True, slots=True)
class RankedObservation:
    """An observation joined with its ranking, as reports read it.

    Serves FR-18.
    """

    run_observation_id: int
    artifact_id: int
    file_location: FileLocation
    ranking: Ranking


@dataclass(frozen=True, slots=True)
class TrendPoint:
    """One axis value at one run, for the trend view.

    Serves FR-22.
    """

    run_id: int
    at: datetime
    axis: str
    value: float


@dataclass(frozen=True, slots=True)
class Trend:
    """Trend points for every axis over a window of days.

    Serves FR-22.
    """

    window_days: int
    points: tuple[TrendPoint, ...]


@runtime_checkable
class ObservationStore(Protocol):
    """Write-side repository. `@runtime_checkable` enables isinstance guards at
    framework entry points; note it checks method presence only, not signatures —
    rely on mypy for signature validation.

    Serves FR-12, FR-13 and FR-14.
    """

    def begin_run(self, meta: RunMeta) -> RunId:
        """Open a run in ``RUNNING`` state and return its id.

        Serves FR-12.
        """

    def complete_run(self, run_id: RunId, status: RunStatus) -> None:
        """Close a run with a terminal status.

        Serves FR-12.
        """

    def upsert_artifact(
        self, run_id: RunId, artifact: Artifact, metrics: list[MetricValue]
    ) -> ArtifactId:
        """Insert or update the deduplicated artifact row and return its id.

        Callers pass shape-invariant metrics only, because the row is
        shared by every shape-identical occurrence. Serves FR-13 and FR-14.
        """

    def try_dormant_shortcut(
        self, run_id: RunId, ast_hash: str, language: str
    ) -> tuple[ArtifactId, list[MetricValue]] | None:
        """Return the cached artifact id and metrics for a known shape, or None.

        The dormant-artifact shortcut of arch §8.2. Serves FR-14 and NFR-7.
        """

    def record_observation(
        self, run_id: RunId, artifact_id: ArtifactId, location: FileLocation
    ) -> None:
        """Link an artifact to a run at one location.

        Serves FR-12.
        """

    def write_ranking(self, run_id: RunId, ranking: Ranking) -> None:
        """Store one ranking row for a run.

        Serves FR-18.
        """

    def write_profile(self, run_id: RunId, profile: Profile) -> None:
        """Store the codebase profile for a run.

        Serves FR-19.
        """


@runtime_checkable
class ObservationQuery(Protocol):
    """Read-side repository. See ObservationStore for the runtime_checkable caveat.

    Reports read only through this Protocol and never compute metrics
    (arch §5.4). Serves FR-20 and NFR-12.
    """

    def get_run(self, run_id: RunId) -> Run:
        """Return one stored run.

        Serves FR-12.
        """

    def get_rankings(self, run_id: RunId, limit: int) -> list[RankedObservation]:
        """Return the top `limit` ranked observations for a run.

        Serves FR-18.
        """

    def get_profile(self, run_id: RunId) -> Profile:
        """Return a run's codebase profile.

        Serves FR-19.
        """

    def get_trend(self, window_days: int) -> Trend:
        """Return trend points within the last `window_days`.

        Serves FR-22.
        """

    def get_artifact_history(self, ast_hash: str) -> list[Observation]:
        """Return every observation of one shape, for change tracking.

        Serves FR-23.
        """
