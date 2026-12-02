"""Size check for the Zombie Code Index: does the ranking just restate size?

For each pinned reference repository the script shallow-fetches the pinned
commit into a temporary directory, runs ``instinct zombie --format json
--top 10`` on it, and counts how many of the 10 hotspots are also among the
10 largest Functions by statement count in the same files. An overlap of
more than 5 means the hotspot list is mostly a list of big functions, which
a size sort would give for free.

This standalone script is never imported by ``src/`` or by pytest. It runs
outside the test suite so that a network clone and a long scan cannot make
the unit tests slow or flaky. The network is reached only through ``git``.
The zombie scan runs as a subprocess so the measured output is exactly what
a user of the CLI sees; the size ranking reuses the CLI's own file discovery
and parser registry in-process so both sides cover the same files.

A failing overlap is recorded, not tuned away: weights, ceilings and this
check stay fixed (see the Size check decision in
docs/plans/2026-11-29-polyglot-zombie-alignment.md). The hotspot tie-break
was reworked on 2026-12-02 and its result is in docs/size-check.md.
Serves PZA-FR-14.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

REFERENCE_COMMITS: dict[str, str] = {
    "requests": "3c7baaa05ab4aa49cc819ce3a819d260de19c157",
    "click": "08b803cf32ceb2ae6a772c62d5da42757a897d44",
    "httpx": "e347fb5e93b91f7cf63a575f595f33db8d90fe20",
}
"""Short repository name to the full 40-character commit SHA it is pinned to.

The SHAs were resolved on 2026-11-29 with ``git ls-remote <url> HEAD`` on
psf/requests, pallets/click and encode/httpx. Pinning a commit, not a
branch, keeps the size check reproducible when the repositories move on.
"""

REPOSITORY_URLS: dict[str, str] = {
    "requests": "https://github.com/psf/requests.git",
    "click": "https://github.com/pallets/click.git",
    "httpx": "https://github.com/encode/httpx.git",
}
"""Short repository name to the clone URL the pinned commit is fetched from."""

TOP_N = 10
"""How many hotspots and how many largest Functions are compared."""

MAX_OVERLAP = 5
"""The largest overlap that still passes; above it the ranking tracks size."""

Key = tuple[str, int, str]
"""A Function's identity in both rankings: relative path, start line, qualified name."""


def fetch(url: str, sha: str, dest: Path) -> None:
    """Shallow-fetch one commit into ``dest`` and check it out.

    ``git init`` plus ``fetch --depth 1 <sha>`` downloads only the pinned
    tree, where ``git clone --depth 1`` could fetch only the branch tip,
    which moves. GitHub serves fetches by full SHA, so no branch is named.
    Serves PZA-FR-14.
    """
    for args in (
        ["init", "--quiet"],
        ["fetch", "--quiet", "--depth", "1", url, sha],
        ["checkout", "--quiet", "FETCH_HEAD"],
    ):
        subprocess.run(["git", "-C", str(dest), *args], check=True)


def hotspot_keys(clone: Path) -> list[Key]:
    """Run ``instinct zombie`` on ``clone`` and return its top hotspots as keys.

    The installed ``instinct`` is called rather than the report code, so the
    check measures the CLI's real JSON output. No ``--fail-above`` gate is
    passed, so a successful scan always exits 0; any non-zero exit is
    therefore a crash or usage error, and ``check=True`` lets it raise
    ``CalledProcessError`` and stop the check rather than record an overlap
    from a broken scan. Serves PZA-FR-14.
    """
    exe = shutil.which("instinct")
    if exe is None:
        raise SystemExit("instinct is not on PATH; run this script with `uv run`")
    proc = subprocess.run(
        [exe, "zombie", str(clone), "--format", "json", "--top", str(TOP_N)],
        check=True,
        capture_output=True,
        text=True,
    )
    report = json.loads(proc.stdout)
    return [(h["file_path"], h["line"], h["qualname"]) for h in report["hotspots"]]


def largest_function_keys(clone: Path) -> list[Key]:
    """Return the ``TOP_N`` Functions with the most statements in ``clone``.

    Files come from the zombie command's own :func:`discover`, with every
    language it supports, and are parsed under the same relative paths, so
    the keys line up with hotspot keys. Ties on statement count break by
    path, line and name so the ranking is deterministic. Unreadable files
    are skipped, as the zombie scan skips them. Serves PZA-FR-14.
    """
    from savviety_instinct.cli.zombie import discover, parse_languages
    from savviety_instinct.parse.adapter import get_adapter

    sized: list[tuple[int, Key]] = []
    for path, rel in discover(clone, parse_languages("python,typescript")):
        try:
            source = path.read_bytes()
        except OSError:
            continue
        result = get_adapter(path.suffix).parse_source(source, rel)
        for fn in result.functions:
            key = (fn.source_range.file_path, fn.source_range.line_start, fn.qualified_name)
            sized.append((fn.statement_count, key))
    sized.sort(key=lambda pair: (-pair[0], pair[1]))
    return [key for _, key in sized[:TOP_N]]


def check(repo: str, sha: str) -> int:
    """Fetch one repository, compare the two rankings and return the overlap.

    The clone lives in a fresh system temporary directory, outside this
    repository, and is removed afterwards. Serves PZA-FR-14.
    """
    with tempfile.TemporaryDirectory(prefix=f"size-check-{repo}-") as tmp:
        clone = Path(tmp)
        fetch(REPOSITORY_URLS[repo], sha, clone)
        largest = set(largest_function_keys(clone))
        return sum(1 for key in hotspot_keys(clone) if key in largest)


def main(argv: Sequence[str] | None = None) -> int:
    """Run the size check, or print the pinned commits with ``--list``.

    Prints ``<repo> <sha> overlap=<n> PASS|FAIL`` per repository and
    returns 0 only when every repository passes, 1 otherwise. Serves PZA-FR-14.
    """
    parser = argparse.ArgumentParser(description="Zombie Code Index size check.")
    parser.add_argument("--list", action="store_true", help="print '<repo> <sha>' per line")
    args = parser.parse_args(argv)
    if args.list:
        for repo, sha in REFERENCE_COMMITS.items():
            print(f"{repo} {sha}")
        return 0
    all_pass = True
    for repo, sha in REFERENCE_COMMITS.items():
        overlap = check(repo, sha)
        passed = overlap <= MAX_OVERLAP
        all_pass = all_pass and passed
        print(f"{repo} {sha} overlap={overlap} {'PASS' if passed else 'FAIL'}", flush=True)
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
