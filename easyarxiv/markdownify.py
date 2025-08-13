"""
TeX → Markdown conversion utilities.

Enhanced to recursively resolve \input/\include and concatenate content into a
single Markdown, preserving order. The conversion remains conservative: LaTeX
is wrapped in fenced code blocks to avoid damaging semantics.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Set, List
import re


def tex_to_markdown(tex_path: Path, root_dir: Optional[Path] = None, output_path: Optional[Path] = None) -> Path:
    """Convert TeX (and its included parts) to a single Markdown file.

    - Recursively resolves \input and \include relative to `root_dir` or
      `tex_path.parent`.
    - Concatenates each TeX unit inside a fenced block with a small header.
    """
    if root_dir is None:
        root_dir = tex_path.parent

    visited: Set[Path] = set()
    order: List[Path] = []

    include_re = re.compile(r"\\(?:input|include)\{([^}]+)\}")

    def dfs(path: Path):
        path = path.resolve()
        if path in visited or not path.exists():
            return
        visited.add(path)
        # Read and enqueue first to keep local content before includes
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            content = ""
        order.append(path)
        # Resolve includes
        for m in include_re.finditer(content):
            rel = m.group(1)
            candidate = (path.parent / rel)
            if candidate.suffix != ".tex":
                candidate = candidate.with_suffix(".tex")
            # Resolve under root_dir if needed
            if not candidate.exists():
                candidate = (root_dir / rel)
                if candidate.suffix != ".tex":
                    candidate = candidate.with_suffix(".tex")
            dfs(candidate)

    dfs(tex_path)

    parts: List[str] = []
    for p in order:
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            text = ""
        parts.append(f"\n<!-- {p.name} -->\n\n```tex\n{text}\n```\n")

    md = "\n".join(parts)
    if output_path is None:
        output_path = tex_path.with_suffix(".md")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(md, encoding="utf-8")
    return output_path
