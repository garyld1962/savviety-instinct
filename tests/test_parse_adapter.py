"""Tests for parse.adapter — Protocol conformance and extension-keyed dispatch."""

from __future__ import annotations

from pathlib import Path

import pytest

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
    adapter = get_adapter(".py")
    assert isinstance(adapter, LanguageAdapter)
    assert adapter is PYTHON_ADAPTER
    assert adapter.language is Language.PYTHON


def test_get_adapter_unregistered_extension_names_supported_extensions() -> None:
    with pytest.raises(ValueError, match=r"\.rs") as excinfo:
        get_adapter(".rs")
    assert "'.py'" in str(excinfo.value)


def test_get_adapter_is_idempotent() -> None:
    """Adapter instances are memoized at module load; successive calls return same object."""
    assert get_adapter(".py") is get_adapter(".py")


def test_registered_extensions_includes_python() -> None:
    assert ".py" in registered_extensions()


class _ClashingAdapter:
    """Stand-in adapter that claims `.py`, which Python already owns."""

    language = Language.PYTHON
    name = "clash"
    extensions = (".py",)

    def parse_source(self, source: bytes, file_path: str) -> ParseResult:
        """Never called: registration must fail first."""
        raise NotImplementedError

    def parse_path(self, path: Path) -> ParseResult:
        """Never called: registration must fail first."""
        raise NotImplementedError


def test_register_rejects_already_claimed_extension() -> None:
    with pytest.raises(ValueError, match=r"\.py"):
        _register(_ClashingAdapter())
    assert get_adapter(".py") is PYTHON_ADAPTER


def test_adapter_exposes_grammar_name_and_extensions() -> None:
    adapter = get_adapter(".py")
    assert adapter.name == "python"
    assert adapter.extensions == (".py",)
