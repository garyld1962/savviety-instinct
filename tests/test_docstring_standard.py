"""Mechanical gate for the docstring standard over the runtime package.

Walks every ``.py`` file under ``src/savviety_instinct/`` with the
standard-library :mod:`ast` module, so the check needs no import of the
package and cannot be fooled by runtime-generated ``__doc__`` values.
Private names (leading ``_``) and members of private classes are outside
the gate because they are not part of the reviewable surface; nested
functions are implementation detail of their enclosing function.
``storage/migrations/`` is excluded because Alembic revisions are frozen
history that the plan forbids editing; a docstring added there would
still be an edit to an applied revision.

Citations are validated against ``docs/02-prd.md`` at test time rather
than a hard-coded list, so a PRD renumbering surfaces here instead of
leaving stale citations in the source. Serves PZA-FR-2.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Iterator
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SRC_ROOT = _REPO_ROOT / "src" / "savviety_instinct"
_PRD = _REPO_ROOT / "docs" / "02-prd.md"

# The lookbehind stops ``FR-2`` matching inside ``PZA-FR-2`` or ``NFR-2``.
_CITATION = re.compile(r"(?<![\w-])(PZA-FR|NFR|FR)-(\d+)\b")
_SERVES = re.compile(r"Serves\s+(?:PZA-FR|NFR|FR)-\d+")
_PZA_MAX = 14

_DocNode = ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef


_FROZEN = _SRC_ROOT / "storage" / "migrations"


def _source_files() -> list[Path]:
    return sorted(p for p in _SRC_ROOT.rglob("*.py") if not p.is_relative_to(_FROZEN))


def _public_nodes(body: list[ast.stmt], prefix: str) -> Iterator[tuple[str, _DocNode]]:
    for node in body:
        if not isinstance(node, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        if node.name.startswith("_"):
            continue
        qualname = f"{prefix}{node.name}"
        yield qualname, node
        if isinstance(node, ast.ClassDef):
            yield from _public_nodes(node.body, f"{qualname}.")


def _documented_nodes(path: Path) -> Iterator[tuple[str, _DocNode]]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    yield "<module>", tree
    yield from _public_nodes(tree.body, "")


def _prd_numbers() -> set[str]:
    text = _PRD.read_text(encoding="utf-8")
    return {f"{kind}-{n}" for kind, n in _CITATION.findall(text) if kind != "PZA-FR"}


_FILES = _source_files()
_IDS = [str(p.relative_to(_SRC_ROOT)) for p in _FILES]


def test_source_tree_is_not_empty() -> None:
    assert _FILES, f"no Python files found under {_SRC_ROOT}"


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_public_surface_has_docstrings_with_serves(path: Path) -> None:
    problems: list[str] = []
    for qualname, node in _documented_nodes(path):
        doc = ast.get_docstring(node)
        if not doc:
            problems.append(f"{qualname}: missing docstring")
        elif not _SERVES.search(doc):
            problems.append(f"{qualname}: docstring lacks 'Serves <citation>'")
    assert not problems, "\n".join(problems)


def _is_public(qualname: str) -> bool:
    """True when no dotted part of ``qualname`` is private.

    Mirrors the :mod:`ast` walk above: a public method of a private class,
    or anything nested under a private name, is outside the gate.
    """
    return not any(part.startswith("_") for part in qualname.split("."))


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_public_surface_is_reasoned(path: Path) -> None:
    """Instinct's own Python adapter must judge every public doc ``REASONED``.

    The :mod:`ast` check above proves a docstring exists; this one proves
    the PZA-FR-7 classifier, the rule ``instinct zombie`` applies to user
    code, accepts it, so the tool passes its own doc-quality bar.
    Serves PZA-FR-2 and PZA-FR-12.
    """
    from savviety_instinct.parse.python import PythonAdapter
    from savviety_instinct.parse.types import DocQualityKind

    result = PythonAdapter().parse_path(path)
    problems = [
        f"{fn.qualified_name}: {fn.doc_quality.value}"
        for fn in result.functions
        if _is_public(fn.qualified_name) and fn.doc_quality is not DocQualityKind.REASONED
    ]
    problems += [
        f"{cls.name}: {cls.doc_quality.value}"
        for cls in result.classes
        if _is_public(cls.name) and cls.doc_quality is not DocQualityKind.REASONED
    ]
    assert not problems, "\n".join(problems)


@pytest.mark.parametrize("path", _FILES, ids=_IDS)
def test_citations_resolve(path: Path) -> None:
    known = _prd_numbers()
    bad: list[str] = []
    for kind, n in _CITATION.findall(path.read_text(encoding="utf-8")):
        cite = f"{kind}-{n}"
        if kind == "PZA-FR":
            if not 1 <= int(n) <= _PZA_MAX:
                bad.append(cite)
        elif cite not in known:
            bad.append(cite)
    assert not bad, f"unknown requirement citations: {sorted(set(bad))}"
