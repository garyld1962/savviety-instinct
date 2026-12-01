"""Tests for parse.adapter — Protocol conformance and extension-keyed dispatch."""

from __future__ import annotations

from pathlib import Path

import pytest

from savviety_instinct.analyze.pipeline import _discover_files
from savviety_instinct.core.types import Language
from savviety_instinct.parse.adapter import (
    LanguageAdapter,
    _register,
    get_adapter,
    registered_extensions,
)
from savviety_instinct.parse.python import PYTHON_ADAPTER
from savviety_instinct.parse.types import ParseResult


def test_get_adapter_python_extension_returns_python_adapter() -> None:
    """``.py`` resolves to the Python adapter singleton."""
    adapter = get_adapter(".py")
    assert isinstance(adapter, LanguageAdapter)
    assert adapter is PYTHON_ADAPTER
    assert adapter.language is Language.PYTHON


def test_get_adapter_unregistered_extension_names_supported_extensions() -> None:
    """An unregistered extension raises ``ValueError`` naming it and the supported ones."""
    with pytest.raises(ValueError, match=r"\.rs") as excinfo:
        get_adapter(".rs")
    assert "'.py'" in str(excinfo.value)


def test_get_adapter_is_idempotent() -> None:
    """Adapter instances are memoized at module load; successive calls return same object."""
    assert get_adapter(".py") is get_adapter(".py")


def test_registered_extensions_includes_python() -> None:
    """``.py`` is among the registered extensions."""
    assert ".py" in registered_extensions()


class _ClashingAdapter:
    """Stand-in adapter that claims `.py`, which Python already owns."""

    #: The language the stand-in reports.
    language = Language.PYTHON
    #: The grammar name the stand-in reports.
    name = "clash"
    #: The extension the stand-in claims, which Python already owns.
    extensions = (".py",)

    def parse_source(self, source: bytes, file_path: str) -> ParseResult:
        """Never called: registration must fail first."""
        raise NotImplementedError

    def parse_path(self, path: Path) -> ParseResult:
        """Never called: registration must fail first."""
        raise NotImplementedError


def test_register_rejects_already_claimed_extension() -> None:
    """Registering a second adapter for ``.py`` raises and leaves the Python adapter in place."""
    with pytest.raises(ValueError, match=r"\.py"):
        _register(_ClashingAdapter())
    assert get_adapter(".py") is PYTHON_ADAPTER


def test_adapter_exposes_grammar_name_and_extensions() -> None:
    """The Python adapter reports the name ``python`` and the extension ``.py``."""
    adapter = get_adapter(".py")
    assert adapter.name == "python"
    assert adapter.extensions == (".py",)


def test_typescript_extensions_resolve_to_typescript_adapter() -> None:
    """``.ts``, ``.mts`` and ``.cts`` resolve to the ``typescript`` adapter."""
    for ext in (".ts", ".mts", ".cts"):
        adapter = get_adapter(ext)
        assert adapter.name == "typescript"
        assert adapter.language is Language.TYPESCRIPT


def test_tsx_extension_resolves_to_tsx_adapter() -> None:
    """``.tsx`` resolves to the ``tsx`` adapter, which reports TypeScript."""
    adapter = get_adapter(".tsx")
    assert adapter.name == "tsx"
    assert adapter.language is Language.TYPESCRIPT


def test_js_has_no_adapter() -> None:
    """``.js`` has no adapter and raises ``ValueError``."""
    with pytest.raises(ValueError, match=r"\.js"):
        get_adapter(".js")


def test_discovery_skips_declaration_and_js_files(tmp_path: Path) -> None:
    """Discovery returns no ``.d.ts`` and no ``.js`` file, in a walk or as the root."""
    for name in ("a.ts", "b.tsx", "c.mts", "c.d.ts", "d.js", "e.py"):
        (tmp_path / name).write_text("")
    found = {p.name for p in _discover_files(tmp_path, [])}
    assert found == {"a.ts", "b.tsx", "c.mts", "e.py"}
    assert _discover_files(tmp_path / "c.d.ts", []) == []
