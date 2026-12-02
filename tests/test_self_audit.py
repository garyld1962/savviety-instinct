"""Self-audit gate: Instinct's own source must score ``HEALTHY``.

Runs the same command CI runs, ``instinct zombie src/ --fail-above 19``,
through :class:`typer.testing.CliRunner` so a regression in the scanned
source fails the test suite locally before it fails the CI step. The
working directory is pinned to the repository root because the command
takes ``src/`` as typed, which keeps the reported ``scan_root`` identical
to the CI run. Serves PZA-FR-12.
"""

from __future__ import annotations

import json
from pathlib import Path

from pytest import MonkeyPatch
from typer.testing import CliRunner

from savviety_instinct.cli.app import app

#: The repository root, used as the working directory of the scan.
_REPO_ROOT = Path(__file__).resolve().parent.parent


def test_instinct_source_passes_its_own_gate(monkeypatch: MonkeyPatch) -> None:
    """The gate exits 0 and the report's band is ``HEALTHY``.

    Exit code 0 alone proves the index is at most 19; the band check
    states the same fact in the report's own terms, so a change to the
    band bounds that left 19 outside ``HEALTHY`` would also fail here.
    Serves PZA-FR-12.
    """
    monkeypatch.chdir(_REPO_ROOT)
    result = CliRunner().invoke(app, ["zombie", "src/", "--fail-above", "19", "--format", "json"])
    report = json.loads(result.stdout)
    assert result.exit_code == 0, f"zombie_index={report['zombie_index']}"
    assert report["band"] == "HEALTHY"
