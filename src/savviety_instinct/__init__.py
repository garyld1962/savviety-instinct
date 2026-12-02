"""Instinct — code intelligence and observation store.

The package root holds only ``__version__`` so ``instinct --version``
and run provenance (``tool_version``, arch §4.3) can read it without
importing the parse or storage layers. Serves FR-8.
"""

__version__ = "0.1.0"
