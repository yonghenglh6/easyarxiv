"""
TeX → Markdown conversion utilities.

This is a minimal implementation that preserves LaTeX by fencing as code when
robust conversion is not trivial. It provides a pluggable surface for future
improvements.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional


def tex_to_markdown(tex_path: Path, root_dir: Optional[Path] = None, output_path: Optional[Path] = None) -> Path:
    """Convert a single TeX file to Markdown.

    Current implementation is a conservative fallback: wraps TeX in a fenced
    code block. Later, this can be replaced with a true converter.
    """
    text = tex_path.read_text(encoding="utf-8", errors="ignore")
    md = f"```tex\n{text}\n```\n"
    if output_path is None:
        output_path = tex_path.with_suffix(".md")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(md, encoding="utf-8")
    return output_path
