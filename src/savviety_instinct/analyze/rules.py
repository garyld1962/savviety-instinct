"""Load per-language cognitive-complexity rule tables from YAML.

Arch §1.2 and §5.5. Rules live in `src/savviety_instinct/core/cognitive_rules/
<lang>.yaml` and are loaded once per process via importlib.resources +
lru_cache. Data-only — the loader is the sole I/O point; the YAML itself
contains no executable code. Serves FR-7.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from importlib import resources
from typing import Any

import yaml

from savviety_instinct.core.types import Language
from savviety_instinct.parse.types import ControlFlowNodeKind


@dataclass(frozen=True, slots=True)
class CognitiveIncrement:
    """One row of the increment table: base increment + whether it deepens nesting.

    The two are separate because they vary independently: in the Python
    table ``elif`` adds to the score without nesting, and ``try``
    nests its handlers at no cost. Serves FR-7.
    """

    base: int
    increments_nesting: bool


@dataclass(frozen=True, slots=True)
class CognitiveRules:
    """A validated increment table for one language.

    [inferred] Frozen and returned from a cached loader, so every metric
    call in a process shares one immutable table. Serves FR-7 and FR-9.
    """

    language: Language
    increments: Mapping[ControlFlowNodeKind, CognitiveIncrement]


#: The cognitive rule file under ``core/cognitive_rules/`` for each language.
_LANG_TO_FILENAME: dict[Language, str] = {
    Language.PYTHON: "python.yaml",
    Language.TYPESCRIPT: "typescript.yaml",
    # Language.RUST / CSHARP added by Slices 7–8
}


@cache
def load_cognitive_rules(language: Language) -> CognitiveRules:
    """Load and validate the rule table for `language`.

    Validation is strict: the YAML's ``language`` must match, every key
    must be a known ``ControlFlowNodeKind``, and every kind must have a
    rule. [inferred] A missing rule would otherwise surface as a
    ``KeyError`` deep inside a metric walk, on whichever file first used
    that construct. Serves FR-7 and NFR-15.
    """
    if language not in _LANG_TO_FILENAME:
        raise ValueError(
            f"No cognitive rules YAML for {language.value!r}. "
            f"Supported: {sorted(lang.value for lang in _LANG_TO_FILENAME)}."
        )
    filename = _LANG_TO_FILENAME[language]
    content = (
        resources.files("savviety_instinct.core.cognitive_rules")
        .joinpath(filename)
        .read_text(encoding="utf-8")
    )
    raw = yaml.safe_load(content)
    if raw.get("language") != language.value:
        raise ValueError(
            f"YAML declares language={raw.get('language')!r} but loader called with "
            f"{language.value!r}"
        )
    return CognitiveRules(language=language, increments=_parse_increments(raw, filename))


def _parse_increments(raw: Any, filename: str) -> dict[ControlFlowNodeKind, CognitiveIncrement]:
    """Turn the YAML ``increments`` table into typed rules, one per control-flow kind.

    Split from :func:`load_cognitive_rules` so the file checks and the
    table checks read as two steps. An unknown kind and a missing kind
    are both errors naming `filename`, so a bad rules file fails at load
    rather than mid-walk. Serves FR-7 and NFR-15.
    """
    increments: dict[ControlFlowNodeKind, CognitiveIncrement] = {}
    for kind_str, rule in raw["increments"].items():
        try:
            kind = ControlFlowNodeKind(kind_str)
        except ValueError as exc:
            raise ValueError(
                f"Unknown ControlFlowNodeKind {kind_str!r} in {filename}; "
                f"add it to the enum or remove the rule."
            ) from exc
        increments[kind] = CognitiveIncrement(
            base=int(rule["base"]),
            increments_nesting=bool(rule["increments_nesting"]),
        )
    missing = set(ControlFlowNodeKind) - set(increments)
    if missing:
        raise ValueError(f"{filename} is missing rules for {sorted(k.value for k in missing)}")
    return increments
