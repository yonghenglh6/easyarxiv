"""
Fine-grained paper structure parsing with optional LLM assistance.

The minimal implementation returns a simple mapping skeleton and defers to
LLM-backed functions when available in the future.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Any


def extract_paper_specific_concepts(main_tex: Path, use_llm: bool = True) -> Dict[str, str]:
    """Extract paper-specific concept names and their content or file refs.

    Minimal heuristic: returns a small set if obvious markers are present.
    """
    text = main_tex.read_text(encoding="utf-8", errors="ignore")
    result: Dict[str, str] = {}
    # very basic hints
    if "\\begin{abstract}" in text:
        result["abstract"] = "inline"
    if "\\section{" in text or "\\section*{" in text:
        result["sections"] = str(main_tex)
    return result


def build_concept_mapping(paper_specific: Dict[str, str], use_llm: bool = True) -> Dict[str, str]:
    """Map paper-specific concepts to a fixed common vocabulary.

    Minimal heuristic mapping.
    """
    mapping: Dict[str, str] = {}
    for key in paper_specific:
        lowered = key.lower()
        if lowered in ("intro", "introduction"):
            mapping[key] = "introduction"
        elif lowered in ("related", "related_work"):
            mapping[key] = "related_work"
        elif lowered in ("method", "approach", "method_overview"):
            mapping[key] = "method"
        elif lowered in ("experiments", "experiment"):
            mapping[key] = "experiments"
        elif lowered in ("results",):
            mapping[key] = "results"
        elif lowered in ("conclusion", "conclusions"):
            mapping[key] = "conclusion"
        elif lowered in ("abstract",):
            mapping[key] = "abstract"
    return mapping


essential_keys = {
    "title",
    "authors",
    "affiliations",
    "abstract",
    "introduction",
    "related_work",
    "method",
    "experiments",
    "results",
    "discussion",
    "conclusion",
    "appendix",
    "acknowledgements",
    "references",
}


def materialize_structure(paper_specific: Dict[str, str], mapping: Dict[str, str], root_dir: Path) -> Dict[str, Any]:
    """Materialize a structure dict resolving file references where possible."""
    standard: Dict[str, Any] = {}
    extra: Dict[str, Any] = {}
    for key, value in paper_specific.items():
        std_key = mapping.get(key)
        target = standard if std_key else extra
        out_key = std_key or key
        if value and (not value.strip().lower() == "inline"):
            path = (root_dir / value) if not value.startswith("/") else Path(value)
            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                content = value
            target[out_key] = content
        else:
            target[out_key] = value
    return {
        "standard": standard,
        "concept_map": mapping,
        "paper_specific": paper_specific,
        "extra": extra,
    }
