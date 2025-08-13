"""
Fine-grained paper structure parsing with optional LLM assistance.

If `agi_utils.query_v2` is available and `use_llm=True`, functions will attempt
to call an LLM to extract paper-specific concepts and to build a mapping to a
fixed vocabulary. Otherwise, heuristics are used as a fallback.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Any, List

# Optional LLM dependency (graceful fallback)
try:  # pragma: no cover - optional
    from agi_utils import query_v2  # type: ignore
    _AGI_AVAILABLE = True
except Exception:  # pragma: no cover
    query_v2 = None  # type: ignore
    _AGI_AVAILABLE = False


def extract_paper_specific_concepts(main_tex: Path, use_llm: bool = True) -> Dict[str, str]:
    """Extract paper-specific concepts. Values can be inline content or
    relative file paths (strings)."""
    text = main_tex.read_text(encoding="utf-8", errors="ignore")

    # LLM path
    if use_llm and _AGI_AVAILABLE and query_v2 is not None:
        try:  # pragma: no cover - network
            system = (
                "You are an expert at analyzing LaTeX papers. "
                "Extract paper-specific concept keys from the given main.tex. "
                "Return a compact JSON object mapping concept_name -> value, where value is either a short inline string (if content is local) or a relative file path (e.g., sections/intro.tex). "
                "Prefer returning file paths for large sections."
            )
            user = (
                "Main.tex content below. Output ONLY JSON (no code fences).\n\n" + text
            )
            resp = query_v2.chat([
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ])
            # Best-effort parse
            import json, re
            candidates = [resp]
            # try to extract JSON snippet if wrapped
            m = re.search(r"\{[\s\S]*\}", resp)
            if m:
                candidates.insert(0, m.group(0))
            for c in candidates:
                try:
                    data = json.loads(c)
                    if isinstance(data, dict):
                        # Keep only str->str
                        return {str(k): str(v) for k, v in data.items()}
                except Exception:
                    continue
        except Exception:
            pass

    # Heuristic fallback
    result: Dict[str, str] = {}
    import re

    # Abstract presence
    if re.search(r"\\begin\{abstract\}([\s\S]*?)\\end\{abstract\}", text):
        result["abstract"] = "inline"

    # Detect includes for typical sections
    include_re = re.compile(r"\\(?:input|include)\{([^}]+)\}")
    includes: List[str] = [m.group(1) for m in include_re.finditer(text)]
    def add_if_contains(keyword: str, concept: str):
        for inc in includes:
            if keyword in inc.lower():
                path = inc if inc.lower().endswith(".tex") else inc + ".tex"
                result[concept] = path
                return
    add_if_contains("intro", "introduction")
    add_if_contains("related", "related_work")
    add_if_contains("method", "method")
    add_if_contains("approach", "method")
    add_if_contains("experiment", "experiments")
    add_if_contains("result", "results")
    add_if_contains("conclusion", "conclusion")
    add_if_contains("appendix", "appendix")

    return result


def build_concept_mapping(paper_specific: Dict[str, str], use_llm: bool = True) -> Dict[str, str]:
    """Map paper-specific concepts to a fixed common vocabulary."""
    keys = list(paper_specific.keys())
    if not keys:
        return {}

    # LLM path
    if use_llm and _AGI_AVAILABLE and query_v2 is not None:
        try:  # pragma: no cover - network
            fixed = sorted(list(essential_keys))
            system = (
                "Map paper-specific concept names to a fixed set of standard concepts. "
                "Return a pure JSON object mapping input_key -> standard_key."
            )
            user = (
                "Input keys: " + ", ".join(keys) + "\n" +
                "Standard concepts: " + ", ".join(fixed) + "\n" +
                "Only include keys that can be mapped."
            )
            resp = query_v2.chat([
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ])
            import json, re
            m = re.search(r"\{[\s\S]*\}", resp)
            candidate = m.group(0) if m else resp
            data = json.loads(candidate)
            if isinstance(data, dict):
                return {str(k): str(v) for k, v in data.items() if str(v) in essential_keys}
        except Exception:
            pass

    # Heuristic fallback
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
        elif lowered in ("discussion",):
            mapping[key] = "discussion"
        elif lowered in ("conclusion", "conclusions"):
            mapping[key] = "conclusion"
        elif lowered in ("abstract",):
            mapping[key] = "abstract"
        elif lowered in ("appendix",):
            mapping[key] = "appendix"
        elif lowered in ("acknowledgements", "acknowledgments", "acknowledgment"):
            mapping[key] = "acknowledgements"
        elif lowered in ("references", "bibliography"):
            mapping[key] = "references"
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
