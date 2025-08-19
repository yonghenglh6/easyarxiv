"""
Compatibility shim for `easyarxiv.translator` expected by tests.
Exports high-level translator APIs and exposes `query_v2` symbol for patching.
"""

from __future__ import annotations

# Expose `query_v2` for tests to patch. If `agi_utils` is unavailable, keep None.
try:  # pragma: no cover - environment dependent
    from agi_utils import query_v2 as query_v2  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    query_v2 = None  # type: ignore

# Re-export the real implementations from the modularized location
from .latex.translator import (
    LatexTranslator,
    DirectoryTranslator,
    translate_directory,
    translate_text,
)

__all__ = [
    "LatexTranslator",
    "DirectoryTranslator",
    "translate_directory",
    "translate_text",
    "query_v2",
]
