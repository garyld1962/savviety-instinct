"""Git subprocess helpers internal to the storage package.

Underscore-prefixed module name signals "internal" — callers outside
`storage/` should not import from here. Git runs as a local
subprocess and never reaches a remote. Serves NFR-1 and NFR-20.
"""

from __future__ import annotations

import subprocess
from pathlib import Path


def git_capture(cwd: Path, args: list[str]) -> str | None:
    """Run a git subcommand in `cwd`. Return stripped stdout, or None on
    any error (non-zero exit, git missing, output empty).

    ``None`` rather than an exception, so missing git history degrades
    to "unavailable" instead of failing the run (arch §9). Serves NFR-20.
    """
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    return result.stdout.strip() or None
