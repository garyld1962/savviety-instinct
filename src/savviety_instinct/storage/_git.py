"""Git subprocess helpers internal to the storage package.

Underscore-prefixed module name signals "internal" — callers outside
`storage/` should not import from here. Git runs as a local
subprocess and never reaches a remote. Serves NFR-1 and NFR-20.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def git_capture(cwd: Path, args: list[str]) -> str | None:
    """Run a git subcommand in `cwd`. Return stripped stdout, or None on
    any error (non-zero exit, git missing, `cwd` missing, output empty).

    ``None`` rather than an exception, so missing git history degrades
    to "unavailable" instead of failing the run (arch §9). The expected
    failures are checked up front and through the exit code rather than
    caught, so no handler stands between an unexpected error and the
    caller: only a missing git, directory or history becomes ``None``.
    Serves NFR-20.
    """
    if shutil.which("git") is None or not cwd.is_dir():
        return None
    result = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None
