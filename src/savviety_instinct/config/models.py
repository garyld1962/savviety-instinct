"""Pydantic v2 config models for .instinct/config.yaml.

Decisions enforced:
- D5: corporate scope → remote_apis_allowed hard-false
- D8: scope is required; no default
- D10: corporate scope → sync_allowed hard-false;
       corporate scope → include_in_cross_project hard-false
- R4 hook: assist_level must be "observe" in MVP (any other value is a
  validation error)
- D5 (extended): corporate scope → llm_backend in {disabled, local, ollama}
  only; anthropic is rejected because it implies outbound API traffic.
- arch §16.5: unknown keys are rejected (extra="forbid")

Serves FR-24, FR-25, FR-27, NFR-1 and NFR-2.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Scope(StrEnum):
    """The repo's declared privacy scope (D8).

    Required with no default, because a silent default would decide
    the privacy posture for the user. Serves FR-24 and FR-25.
    """

    PERSONAL = "personal"
    CORPORATE = "corporate"
    OPEN_SOURCE = "open-source"


class AssistLevel(StrEnum):
    """Assist levels. Note: string values use underscore (e.g., ``patch_assist``)
    to match the Python attribute name. Scope uses a hyphen (``open-source``)
    because the term itself is hyphenated. The inconsistency is intentional —
    do not normalise both to the same style.

    [inferred] All four levels are declared now so a config written for Release 4
    fails validation with a clear message instead of an unknown-value
    error. Serves FR-24.
    """

    OBSERVE = "observe"
    SUGGEST = "suggest"
    PATCH_ASSIST = "patch_assist"
    APPLY = "apply"


class LlmBackend(StrEnum):
    """Where a future LLM call would go.

    Declared in the MVP, where only ``DISABLED`` is used, so the
    corporate guardrail can already reject ``ANTHROPIC`` (D5).
    Serves NFR-1 and NFR-2.
    """

    DISABLED = "disabled"
    LOCAL = "local"
    OLLAMA = "ollama"
    ANTHROPIC = "anthropic"


class InstinctConfig(BaseModel):
    """Validated Instinct configuration.

    Required fields: `scope`. All others have safe defaults. [inferred] The
    model is frozen so the config hashed into ``runs.config_hash`` cannot
    change during a run, and unknown keys are rejected so a typo is an
    error rather than an ignored setting (arch §16.5).
    Serves FR-24, FR-27 and NFR-2.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    scope: Scope

    # D5 / D8 / D10 flags
    sync_allowed: bool = False
    remote_apis_allowed: bool = False
    include_in_cross_project: bool = False

    # R2+ / R4 reserved, validated in MVP
    llm_backend: LlmBackend = LlmBackend.DISABLED
    assist_level: AssistLevel = AssistLevel.OBSERVE

    suppress: list[str] = Field(
        default_factory=lambda: [
            "**/tests/**",
            "**/test_*.py",
            "**/*_test.py",
            "**/migrations/**",
            "**/__pycache__/**",
            "**/.venv/**",
            "**/build/**",
            "**/dist/**",
            "**/conftest.py",
        ],
        description="Glob patterns of files/directories to exclude from analysis.",
    )

    @model_validator(mode="after")
    def _enforce_mvp_assist_level(self) -> InstinctConfig:
        """Reject any assist_level except OBSERVE (R4 hook).

        Must run before ``_enforce_corporate_guardrails`` so R4 reserved values
        are gated before we check corporate-specific rules. Pydantic v2 runs
        @model_validator(mode="after") in definition order — do not reorder.
        """
        if self.assist_level is not AssistLevel.OBSERVE:
            raise ValueError(
                f"assist_level must be 'observe' in MVP (got {self.assist_level.value!r}); "
                "other levels are reserved for Release 4."
            )
        return self

    @model_validator(mode="after")
    def _enforce_corporate_guardrails(self) -> InstinctConfig:
        """Apply D5 / D8 / D10 hard guarantees for ``scope: corporate``.

        Accumulates all violations and raises a single ValueError listing every
        one, so the caller sees the full picture in a single pass rather than
        whack-a-mole'ing one field at a time. The rules are a table of
        ``(broken, message)`` pairs rather than one ``if`` each, so adding a
        guarantee adds a row, not another independent branch.
        """
        if self.scope is not Scope.CORPORATE:
            return self
        rules = (
            (
                self.sync_allowed,
                "sync_allowed must be false when scope is 'corporate' (D10 hard guarantee)",
            ),
            (
                self.remote_apis_allowed,
                "remote_apis_allowed must be false when scope is 'corporate' (D5 hard guarantee)",
            ),
            (
                self.include_in_cross_project,
                "include_in_cross_project must be false when scope is 'corporate' "
                "(D8 hard guarantee)",
            ),
            (
                self.llm_backend is LlmBackend.ANTHROPIC,
                "llm_backend='anthropic' is not allowed when scope is 'corporate' "
                "(D5 hard guarantee — outbound API traffic from corporate code)",
            ),
        )
        violations = [message for broken, message in rules if broken]
        if violations:
            raise ValueError("; ".join(violations))
        return self
