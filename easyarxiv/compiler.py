"""
Compatibility shim for `easyarxiv.compiler` expected by tests.
Re-exports compiler APIs from `easyarxiv.latex.compiler`.
"""

from __future__ import annotations

from .latex.compiler import LatexCompiler, compile_pdf

__all__ = ["LatexCompiler", "compile_pdf"]
