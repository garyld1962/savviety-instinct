"""Doc quality for Functions and Classes in both languages.

The classifier is tested once as a pure function, then the same cases are
run through both adapters for Functions and Classes, so a Python
docstring and a TypeScript JSDoc comment with the same words always get
the same verdict. Serves PZA-FR-7.
"""

from __future__ import annotations

import pytest

from savviety_instinct.parse.doc_quality import classify_doc_quality
from savviety_instinct.parse.python import PYTHON_ADAPTER
from savviety_instinct.parse.types import DocQualityKind, ParseResult
from savviety_instinct.parse.typescript import TSX_ADAPTER, TYPESCRIPT_ADAPTER

#: Function ``load_user_profile(user_id, cache)``: name and parameter words
#: are load, user, profile, id and cache.
FN_AT_70 = "Load user profile cache user id load network disk retry."
"""Ten words, seven of which repeat the Function's name or parameters."""

FN_UNDER_70 = "Load user profile cache user id fetch network disk retry."
"""The same doc with one repeated word swapped out: six of ten."""

#: Class ``UserProfileCache``: name words are user, profile and cache.
CLASS_AT_70 = "User profile cache user profile cache user network disk retry."
"""Ten words, seven of which repeat the Class name."""

CLASS_UNDER_70 = "User profile cache user profile cache fetch network disk retry."
"""The same doc with one repeated word swapped out: six of ten."""

ONLY_STOPWORDS_AND_TAGS = "The of and it. @param :param Args: @returns"
"""A doc with nothing left once stopwords and tags are dropped."""


def _cited(doc: str) -> str:
    """Return a doc that repeats the symbol fully but cites a requirement."""
    return doc.replace("network disk retry", "user cache user") + " Serves PZA-FR-3."


# ---------- the pure classifier ----------


def test_exactly_seventy_percent_is_parrot() -> None:
    """Seven repeated words of ten meets the 70% threshold."""
    got = classify_doc_quality(FN_AT_70, "load_user_profile", ("user_id", "cache"))
    assert got is DocQualityKind.PARROT


def test_one_word_under_seventy_percent_is_reasoned() -> None:
    """Six repeated words of ten falls under the threshold."""
    got = classify_doc_quality(FN_UNDER_70, "load_user_profile", ("user_id", "cache"))
    assert got is DocQualityKind.REASONED


def test_citation_forces_reasoned_at_full_overlap() -> None:
    """A requirement citation wins even when every other word repeats."""
    doc = "Load user profile. Serves PZA-FR-3."
    assert classify_doc_quality(doc, "load_user_profile", ()) is DocQualityKind.REASONED


@pytest.mark.parametrize("citation", ["FR-12", "NFR-22", "ADR-4", "PZA-FR-7"])
def test_every_citation_form_forces_reasoned(citation: str) -> None:
    """Each of the three citation patterns forces REASONED."""
    got = classify_doc_quality(f"Load user profile {citation}", "load_user_profile", ())
    assert got is DocQualityKind.REASONED


def test_only_stopwords_and_tags_is_parrot() -> None:
    """A doc with no remaining words says nothing, so it is PARROT."""
    got = classify_doc_quality(ONLY_STOPWORDS_AND_TAGS, "load_user_profile", ())
    assert got is DocQualityKind.PARROT


def test_no_doc_is_missing() -> None:
    """No doc at all is MISSING, not PARROT."""
    assert classify_doc_quality(None, "load_user_profile", ()) is DocQualityKind.MISSING


def test_camel_case_and_underscores_split_alike() -> None:
    """``loadUserProfile`` and ``load_user_profile`` give the same words."""
    snake = classify_doc_quality(FN_AT_70, "load_user_profile", ("user_id", "cache"))
    camel = classify_doc_quality(FN_AT_70, "loadUserProfile", ("userId", "cache"))
    assert snake is camel is DocQualityKind.PARROT


# ---------- through the adapters ----------


def _py_function(doc: str | None) -> str:
    """Python source for ``load_user_profile`` with `doc` as its docstring."""
    body = f'    """{doc}"""\n' if doc is not None else ""
    return f"def load_user_profile(user_id, cache):\n{body}    return cache[user_id]\n"


def _ts_function(doc: str | None) -> str:
    """TypeScript source for ``loadUserProfile`` with `doc` as its JSDoc."""
    head = f"/** {doc} */\n" if doc is not None else ""
    return f"{head}function loadUserProfile(userId, cache) {{\n  return cache[userId];\n}}\n"


def _py_class(doc: str | None) -> str:
    """Python source for class ``UserProfileCache`` with `doc` as its docstring."""
    body = f'    """{doc}"""\n' if doc is not None else "    pass\n"
    return f"class UserProfileCache:\n{body}"


def _ts_class(doc: str | None) -> str:
    """TypeScript source for class ``UserProfileCache`` with `doc` as its JSDoc."""
    head = f"/**\n * {doc}\n */\n" if doc is not None else ""
    return f"{head}class UserProfileCache {{}}\n"


def _parse(language: str, source: str) -> ParseResult:
    """Parse `source` with the adapter for `language` and require a clean parse."""
    adapter = PYTHON_ADAPTER if language == "python" else TYPESCRIPT_ADAPTER
    result = adapter.parse_source(source.encode(), f"<test>.{language}")
    assert result.ok, result.errors
    return result


#: Case id, function doc, class doc and the doc quality both must be given.
CASES = [
    ("at-70", FN_AT_70, CLASS_AT_70, DocQualityKind.PARROT),
    ("under-70", FN_UNDER_70, CLASS_UNDER_70, DocQualityKind.REASONED),
    ("cited", _cited(FN_AT_70), _cited(CLASS_AT_70), DocQualityKind.REASONED),
    ("stopwords", ONLY_STOPWORDS_AND_TAGS, ONLY_STOPWORDS_AND_TAGS, DocQualityKind.PARROT),
    ("missing", None, None, DocQualityKind.MISSING),
]


@pytest.mark.parametrize("language", ["python", "typescript"])
@pytest.mark.parametrize(
    ("fn_doc", "expected"),
    [pytest.param(fn_doc, want, id=case) for case, fn_doc, _, want in CASES],
)
def test_function_doc_quality(language: str, fn_doc: str | None, expected: DocQualityKind) -> None:
    """Functions get the classifier's verdict on their docstring or JSDoc."""
    build = _py_function if language == "python" else _ts_function
    (fn,) = _parse(language, build(fn_doc)).functions
    assert fn.doc_quality is expected


@pytest.mark.parametrize("language", ["python", "typescript"])
@pytest.mark.parametrize(
    ("class_doc", "expected"),
    [pytest.param(class_doc, want, id=case) for case, _, class_doc, want in CASES],
)
def test_class_doc_quality(language: str, class_doc: str | None, expected: DocQualityKind) -> None:
    """Classes get the classifier's verdict on their docstring or JSDoc."""
    build = _py_class if language == "python" else _ts_class
    (cls,) = _parse(language, build(class_doc)).classes
    assert cls.doc_quality is expected


def test_cited_case_really_is_full_overlap() -> None:
    """Guard the fixture: without the citation the cited doc is 100% repeats."""
    doc = _cited(FN_AT_70).replace(" Serves PZA-FR-3.", "")
    assert classify_doc_quality(doc, "load_user_profile", ("user_id", "cache")) is (
        DocQualityKind.PARROT
    )


# ---------- TypeScript doc comment placement ----------


#: TypeScript source with comments placed in each position a doc comment might be.
TS_PLACEMENTS = """
/** Fetch network disk retry. */
export function exported() {}

/** Fetch network disk retry. */
export const arrow = () => 1;

// Fetch network disk retry.
// Spread over two line comments.
function lined() {}

/* Plain block comments are not doc comments. */
function plainBlock() {}

/** Separated by a blank line, so not attached. */

function detached() {}

work(); // Fetch network disk retry.
function trailing() {}

/** Fetch network disk retry. */
export class Exported {
  /** Fetch network disk retry. */
  method() {}

  /** Fetch network disk retry. */
  field = () => 1;

  bare() {}

  /** Fetch network disk retry. */
  @Get() decoratedInline() {}

  /** Fetch network disk retry. */
  @Get()
  @UseGuards(Guard)
  decoratedAbove() {}

  @Get()
  decoratedBare() {}

  /** Separated by a blank line, so not attached. */

  @Get()
  decoratedDetached() {}
}
"""


@pytest.mark.parametrize("adapter", [TYPESCRIPT_ADAPTER, TSX_ADAPTER], ids=["ts", "tsx"])
def test_typescript_doc_comment_attaches_to_the_declaration_it_precedes(adapter: object) -> None:
    """JSDoc and line comments directly above a declaration are its doc."""
    result = adapter.parse_source(TS_PLACEMENTS.encode(), "<test>.ts")  # type: ignore[attr-defined]
    assert result.ok, result.errors
    got = {fn.qualified_name: fn.doc_quality for fn in result.functions}
    assert got == {
        "exported": DocQualityKind.REASONED,
        "arrow": DocQualityKind.REASONED,
        "lined": DocQualityKind.REASONED,
        "plainBlock": DocQualityKind.MISSING,
        "detached": DocQualityKind.MISSING,
        "trailing": DocQualityKind.MISSING,
        "Exported.method": DocQualityKind.REASONED,
        "Exported.field": DocQualityKind.REASONED,
        "Exported.bare": DocQualityKind.MISSING,
        "Exported.decoratedInline": DocQualityKind.REASONED,
        "Exported.decoratedAbove": DocQualityKind.REASONED,
        "Exported.decoratedBare": DocQualityKind.MISSING,
        "Exported.decoratedDetached": DocQualityKind.MISSING,
    }
    (cls,) = result.classes
    assert cls.doc_quality is DocQualityKind.REASONED


def test_python_method_docstring_and_nondoc_first_statement() -> None:
    """A method docstring is read; a string that is not first is not a doc."""
    source = (
        "class Box:\n"
        "    def size(self):\n"
        '        """Fetch network disk retry."""\n'
        "        return 1\n"
        "    def late(self):\n"
        "        x = 1\n"
        '        "not a docstring"\n'
        "        return x\n"
    )
    result = _parse("python", source)
    got = {fn.qualified_name: fn.doc_quality for fn in result.functions}
    assert got == {"Box.size": DocQualityKind.REASONED, "Box.late": DocQualityKind.MISSING}
    assert result.classes[0].doc_quality is DocQualityKind.MISSING
