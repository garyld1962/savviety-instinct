"""LanguageAdapter Protocol and extension-keyed registry (arch §5.5).

The registry is keyed by file extension rather than by `Language` because
one language can own several grammars: TypeScript parses `.ts` with one
tree-sitter grammar and `.tsx` with another, yet both report
`Language.TYPESCRIPT`. Keying by extension lets the pipeline dispatch on
`path.suffix` alone, and keeps a single registry instead of a second
grammar-level lookup.

Adapters register at this module's import time, not lazily, so a clash
between two adapters claiming one extension fails at import rather than
midway through a run. Serves PZA-FR-3.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from savviety_instinct.core.types import Language
from savviety_instinct.parse.types import ParseResult


@runtime_checkable
class LanguageAdapter(Protocol):
    """Parses source into normalized `ParseResult`.

    Implementations MUST be stateless (or memoized-stateful in a thread-safe
    way) so the dispatcher can hold a single instance per grammar. Serves
    PZA-FR-3.
    """

    language: Language
    """The language every `ParseResult` from this adapter reports."""

    name: str
    """The tree-sitter grammar name, e.g. ``"python"`` or ``"tsx"``.

    Distinct from :attr:`language` because one language may have several
    grammars.
    """

    extensions: tuple[str, ...]
    """File suffixes this adapter claims, each with its leading dot."""

    def parse_source(self, source: bytes, file_path: str) -> ParseResult:
        """Parse in-memory `source`, attributing results to `file_path`.

        [inferred] Separate from :meth:`parse_path` so tests and callers that
        already hold bytes avoid a filesystem round trip. Serves PZA-FR-3.
        """
        ...

    def parse_path(self, path: Path) -> ParseResult:
        """Read and parse `path`; I/O failure becomes a `ParseError`.

        Returning an error instead of raising lets the run continue past an
        unreadable file. Serves FR-5 and NFR-10.
        """
        ...


_REGISTRY: dict[str, LanguageAdapter] = {}
"""Map from file extension (with leading dot) to the adapter that owns it."""


def _register(adapter: LanguageAdapter) -> None:
    """Claim each of `adapter.extensions` in :data:`_REGISTRY`.

    Raises `ValueError` if any extension is already claimed, before mutating
    the registry, so a clash leaves the earlier owner in place. Silent
    last-writer-wins would let import order decide which grammar parses a
    file.
    """
    claimed = [ext for ext in adapter.extensions if ext in _REGISTRY]
    if claimed:
        owners = sorted({_REGISTRY[ext].name for ext in claimed})
        raise ValueError(
            f"Adapter {adapter.name!r} claims extension(s) {claimed} already registered by {owners}"
        )
    for ext in adapter.extensions:
        _REGISTRY[ext] = adapter


def get_adapter(extension: str) -> LanguageAdapter:
    """Return the adapter registered for `extension` (e.g. ``path.suffix``).

    Raises `ValueError` naming the supported extensions so a caller passing
    an unsupported file gets an actionable message. Serves PZA-FR-3
    and NFR-15.
    """
    if extension not in _REGISTRY:
        raise ValueError(
            f"No adapter registered for extension {extension!r}. "
            f"Supported extensions: {sorted(_REGISTRY)}"
        )
    return _REGISTRY[extension]


def registered_extensions() -> frozenset[str]:
    """Return every extension with a registered adapter.

    File discovery filters on this set, so registering an adapter is the
    only step needed for the pipeline to start picking up its files.
    Serves PZA-FR-3.
    """
    return frozenset(_REGISTRY)


# Import side-effects register adapters. Keep this at the bottom to avoid
# circular imports.
from savviety_instinct.parse.python import PYTHON_ADAPTER  # noqa: E402
from savviety_instinct.parse.typescript import TSX_ADAPTER, TYPESCRIPT_ADAPTER  # noqa: E402

_register(PYTHON_ADAPTER)
_register(TYPESCRIPT_ADAPTER)
_register(TSX_ADAPTER)
