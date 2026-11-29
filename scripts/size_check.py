"""Size check for the Zombie Code Index: pinned reference repositories.

This standalone script is never imported by ``src/`` or by pytest. It runs
outside the test suite so that a network clone and a long scan cannot make
the unit tests slow or flaky. Task 14 adds the measurement; this task holds
only the pinned reference commits. Serves PZA-FR-14.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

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


def main(argv: Sequence[str] | None = None) -> int:
    """Parse arguments and print the pinned commits for ``--list``.

    Without ``--list`` the script prints usage and returns 2, matching the
    exit-code rule for a usage error. Serves PZA-FR-14.
    """
    parser = argparse.ArgumentParser(description="Zombie Code Index size check.")
    parser.add_argument("--list", action="store_true", help="print '<repo> <sha>' per line")
    args = parser.parse_args(argv)
    if not args.list:
        parser.print_usage(sys.stderr)
        return 2
    for repo, sha in REFERENCE_COMMITS.items():
        print(f"{repo} {sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
