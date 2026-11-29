"""File reading shared by every language adapter.

Each adapter used to carry its own copy of "read the bytes, or return an
empty result with one ``IO`` error", differing only in the language it
reported. One copy here keeps the unreadable-file contract identical for
every grammar, so a fix to it cannot reach one language and miss the
other. It lives in its own module, not in ``parse/adapter.py``, because
the registry imports the adapters and an adapter importing the registry
back would be circular. Serves FR-5, NFR-10 and PZA-FR-3.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from savviety_instinct.core.types import Language
from savviety_instinct.parse.types import ParseError, ParseErrorKind, ParseResult


def read_and_parse(
    path: Path, language: Language, parse_source: Callable[[bytes, str], ParseResult]
) -> ParseResult:
    """Read `path` and hand its bytes to `parse_source`, or report why it could not.

    An ``OSError`` becomes an empty result for `language` carrying one
    ``IO`` error instead of propagating, so a run skips the file and
    continues. Serves FR-5 and NFR-10.
    """
    try:
        source = path.read_bytes()
    except OSError as exc:
        return ParseResult(
            file_path=str(path),
            language=language,
            functions=(),
            classes=(),
            call_sites=(),
            errors=(ParseError(kind=ParseErrorKind.IO, message=str(exc), source_range=None),),
        )
    return parse_source(source, str(path))
