"""Config loading, validation, and scaffolding.

Config is its own layer directly above ``core`` (arch §2) so the CLI
and the pipeline read one validated ``InstinctConfig`` and never
parse YAML themselves. Serves FR-24.
"""

from savviety_instinct.config.loader import (
    ConfigFileError,
    load_config,
    save_config,
    scaffold_default_config,
)
from savviety_instinct.config.models import (
    AssistLevel,
    InstinctConfig,
    LlmBackend,
    Scope,
)

__all__ = [
    "AssistLevel",
    "ConfigFileError",
    "InstinctConfig",
    "LlmBackend",
    "Scope",
    "load_config",
    "save_config",
    "scaffold_default_config",
]
