"""Language-neutral doc quality classifier.

Both adapters hand this module the doc text they found (a Python
docstring or a TypeScript doc comment, markers already stripped), the
symbol's name and its parameter names. Keeping the rule here, as a pure
function over strings, means the two languages cannot drift apart and
the 70% threshold can be tested without parsing anything.

The rule: a citation of a requirement or ADR makes a doc ``REASONED``
outright, since it points the reader at the reason. Otherwise the doc is
lowercased and split into words, stopwords and doc tags are dropped, and
the doc is ``PARROT`` when 70% or more of the remaining words repeat a
word of the name or parameters, or when no words remain. Serves PZA-FR-7.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from savviety_instinct.parse.types import DocQualityKind

#: A citation of a requirement or decision record. Matched on the raw text,
#: before lowercasing, because the identifiers are upper case by convention.
_CITATION = re.compile(r"PZA-FR-\d+|N?FR-\d+|ADR-\d+")

#: Doc tags that structure a doc without saying anything. Removed before
#: splitting so ``@param`` does not leave a word ``param`` behind.
_DOC_TAGS = re.compile(
    r"@(?:param|returns?|throws|raises)\b"
    r"|:(?:param|returns?|raises|type|rtype)\b"
    r"|\b(?:Args|Returns|Raises):"
)

#: One word: an upper-case run before a capitalized word (``HTTP`` in
#: ``HTTPServer``), a capitalized or lower-case word, or a trailing
#: upper-case run. Underscores, digits and punctuation separate words, so
#: snake_case and camelCase split the same way.
_WORD = re.compile(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+")

#: Fixed English stopwords. Fixed rather than configurable so the same doc
#: always gets the same verdict on every machine.
_STOPWORDS: frozenset[str] = frozenset(
    [
        "a",
        "about",
        "above",
        "after",
        "again",
        "against",
        "all",
        "also",
        "an",
        "and",
        "any",
        "are",
        "as",
        "at",
        "be",
        "because",
        "been",
        "before",
        "being",
        "below",
        "between",
        "both",
        "but",
        "by",
        "can",
        "could",
        "did",
        "do",
        "does",
        "doing",
        "down",
        "during",
        "each",
        "else",
        "few",
        "for",
        "from",
        "further",
        "had",
        "has",
        "have",
        "having",
        "he",
        "her",
        "here",
        "hers",
        "him",
        "his",
        "how",
        "i",
        "if",
        "in",
        "into",
        "is",
        "it",
        "its",
        "itself",
        "just",
        "may",
        "me",
        "might",
        "more",
        "most",
        "must",
        "my",
        "no",
        "nor",
        "not",
        "now",
        "of",
        "off",
        "on",
        "once",
        "only",
        "or",
        "other",
        "our",
        "out",
        "over",
        "own",
        "same",
        "she",
        "should",
        "so",
        "some",
        "such",
        "than",
        "that",
        "the",
        "their",
        "them",
        "then",
        "there",
        "these",
        "they",
        "this",
        "those",
        "through",
        "to",
        "too",
        "under",
        "until",
        "up",
        "upon",
        "us",
        "very",
        "via",
        "was",
        "we",
        "were",
        "what",
        "when",
        "where",
        "which",
        "while",
        "who",
        "whom",
        "why",
        "will",
        "with",
        "would",
        "you",
        "your",
    ]
)

_PARROT_PERCENT = 70
"""Share of repeated words, in whole percent, at or above which a doc is a parrot."""


def _words(text: str) -> list[str]:
    """Split `text` into lowercase words, separating snake_case and camelCase."""
    return [w.lower() for w in _WORD.findall(text)]


def classify_doc_quality(
    doc: str | None, symbol_name: str, parameter_names: Iterable[str]
) -> DocQualityKind:
    """Classify `doc` for the symbol `symbol_name` with `parameter_names`.

    ``None`` means the symbol has no doc and is ``MISSING``; any string,
    even an empty one, is a doc and is judged on its words. The threshold
    is compared in integers (``100 * repeated >= 70 * total``) so exactly
    70% is a parrot with no floating-point edge. Serves PZA-FR-7.
    """
    if doc is None:
        return DocQualityKind.MISSING
    if _CITATION.search(doc):
        return DocQualityKind.REASONED
    remaining = [w for w in _words(_DOC_TAGS.sub(" ", doc)) if w not in _STOPWORDS]
    if not remaining:
        return DocQualityKind.PARROT
    echoed = set(_words(symbol_name))
    for name in parameter_names:
        echoed.update(_words(name))
    repeated = sum(1 for w in remaining if w in echoed)
    if 100 * repeated >= _PARROT_PERCENT * len(remaining):
        return DocQualityKind.PARROT
    return DocQualityKind.REASONED
