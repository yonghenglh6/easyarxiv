"""
Fine-grained paper structure parsing with optional LLM assistance.

If `agi_utils.query_v2` is available and `use_llm=True`, functions will attempt
to call an LLM to extract paper-specific concepts and to build a mapping to a
fixed vocabulary. Otherwise, heuristics are used as a fallback.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Any, List, Optional

# Optional LLM dependency (graceful fallback)
try:  # pragma: no cover - optional
    from agi_utils import query_v2  # type: ignore
    _AGI_AVAILABLE = True
except Exception:  # pragma: no cover
    query_v2 = None  # type: ignore
    _AGI_AVAILABLE = False


def extract_paper_specific_concepts(
    main_tex: Path,
    use_llm: bool = True,
    root_dir: Optional[Path] = None,
) -> Dict[str, str]:
    """Extract paper-specific concepts. Values can be inline content or
    relative file paths (strings)."""
    text = main_tex.read_text(encoding="utf-8", errors="ignore")

    # LLM path
    if use_llm and _AGI_AVAILABLE and query_v2 is not None:
        try:  # pragma: no cover - network
            # Prepare context
            file_list_snippet = ""
            try:
                rd = root_dir or main_tex.parent
                candidates = [str(p.relative_to(rd)) for p in rd.rglob('*.tex')]
                candidates = candidates[:80]
                file_list_snippet = "\nFiles (relative):\n- " + "\n- ".join(candidates)
            except Exception:
                pass
            preview = text[:4000]

            system = (
                "You are an expert at analyzing LaTeX papers. "
                "Task: extract paper-specific concept keys from the provided main.tex and file list. "
                "Return JSON only (no code fences). "
                "Keys should be concise (e.g., intro, introduction, related_work, method, experiments, results, discussion, conclusion, appendix, acknowledgements, references, title, authors, affiliations, abstract). "
                "Values should be either a short inline string or a relative file path (e.g., sections/intro.tex). Prefer file paths for long sections."
            )
            user = (
                "Main.tex (truncated):\n" + preview + file_list_snippet + "\nOutput JSON mapping concept_name -> value."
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
                        # Allow nested under 'paper_specific'
                        if 'paper_specific' in data and isinstance(data['paper_specific'], dict):
                            data = data['paper_specific']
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
                "Return a pure JSON object mapping input_key -> standard_key. "
                "Only include keys that can be mapped."
            )
            user = (
                "Input keys: " + ", ".join(keys) + "\n" +
                "Standard concepts: " + ", ".join(fixed) + "\n" +
                "Rules: prefer introduction for intro, related_work for related, method for approach/method, experiments/results/discussion/conclusion accordingly; handle appendix/acknowledgements/references."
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


def llm_fill_missing_standard(
    structure: Dict[str, Any],
    main_tex: Path,
    root_dir: Path,
) -> Dict[str, Any]:
    """Use LLM to fill missing standard keys by proposing file paths or inline.

    Returns an updated structure dict (does not mutate original).
    """
    if not (_AGI_AVAILABLE and query_v2 is not None):
        return structure

    # Determine missing keys
    std = dict(structure.get('standard') or {})
    missing = [k for k in essential_keys if k not in std]
    if not missing:
        return structure

    # Prepare context
    try:
        main_text = main_tex.read_text(encoding='utf-8', errors='ignore')[:4000]
    except Exception:
        main_text = ''
    try:
        files = [str(p.relative_to(root_dir)) for p in root_dir.rglob('*.tex')]
        files = files[:120]
    except Exception:
        files = []

    system = (
        "Given a LaTeX project, for each requested standard concept, suggest either "
        "a relative .tex file path that contains it or provide a short inline summary. "
        "Return JSON only with shape: {standard: value}."
    )
    user = (
        "Missing standard concepts: " + ", ".join(sorted(missing)) + "\n" +
        "Files (relative):\n- " + "\n- ".join(files) + "\n" +
        "Main.tex (truncated):\n" + main_text
    )
    try:  # pragma: no cover - network
        resp = query_v2.chat([
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ])
        import json, re
        m = re.search(r"\{[\s\S]*\}", resp)
        candidate = m.group(0) if m else resp
        data = json.loads(candidate)
        if isinstance(data, dict):
            # Resolve file paths to content when possible
            for k, v in data.items():
                if not isinstance(v, str):
                    continue
                val = v
                # path-like heuristic
                if '/' in v or v.endswith('.tex'):
                    p = (root_dir / v)
                    if p.suffix != '.tex':
                        p = p.with_suffix('.tex')
                    try:
                        val = p.read_text(encoding='utf-8', errors='ignore')
                    except Exception:
                        val = v
                std[k] = val
        return {
            **structure,
            'standard': std,
        }
    except Exception:
        return structure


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


def materialize_structure(
    paper_specific: Dict[str, str],
    mapping: Dict[str, str],
    root_dir: Path,
    main_tex: Optional[Path] = None,
) -> Dict[str, Any]:
    """Materialize a structure dict resolving file references and inline content.

    If `main_tex` is provided, attempts to extract inline content for standard
    keys such as title, authors, affiliations, abstract, and major sections.
    """
    standard: Dict[str, Any] = {}
    extra: Dict[str, Any] = {}

    main_text: Optional[str] = None
    if main_tex and main_tex.exists():
        try:
            main_text = main_tex.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            main_text = None

    def _read_tex_file(rel_or_abs: str) -> str:
        p = (root_dir / rel_or_abs) if not rel_or_abs.startswith("/") else Path(rel_or_abs)
        if p.suffix != ".tex":
            p = p.with_suffix(".tex")
        try:
            return p.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            return rel_or_abs

    def _extract_inline_for_key(std_key: str) -> Optional[str]:
        if not main_text:
            return None
        import re
        if std_key == "title":
            m = re.search(r"\\title\{([\s\S]*?)\}", main_text)
            return m.group(1).strip() if m else None
        if std_key == "authors":
            # Collect author names from \author{...} replacing \and with commas
            m = re.search(r"\\author\{([\s\S]*?)\}", main_text)
            if m:
                block = m.group(1)
                block = re.sub(r"\\and", ", ", block)
                return block.strip()
            return None
        if std_key in ("affiliations",):
            m = re.search(r"\\affil\{([\s\S]*?)\}", main_text)
            return m.group(1).strip() if m else None
        if std_key == "abstract":
            m = re.search(r"\\begin\{abstract\}([\s\S]*?)\\end\{abstract\}", main_text)
            return m.group(1).strip() if m else None
        # Sections by name
        section_map = {
            "introduction": r"\\section\*?\{[^}]*intro[^}]*\}",
            "related_work": r"\\section\*?\{[^}]*related[^}]*\}",
            "method": r"\\section\*?\{[^}]*(method|approach)[^}]*\}",
            "experiments": r"\\section\*?\{[^}]*experiment[^}]*\}",
            "results": r"\\section\*?\{[^}]*result[^}]*\}",
            "discussion": r"\\section\*?\{[^}]*discussion[^}]*\}",
            "conclusion": r"\\section\*?\{[^}]*conclusion[^}]*\}",
            "acknowledgements": r"\\section\*?\{[^}]*acknowledg[^}]*\}",
        }
        pat = section_map.get(std_key)
        if pat:
            # Capture content between this section and the next \section
            try:
                start_m = re.search(pat, main_text, flags=re.IGNORECASE)
                if not start_m:
                    return None
                start = start_m.end()
                next_m = re.search(r"\n\\section\*?\{", main_text[start:])
                end = start + next_m.start() if next_m else len(main_text)
                return main_text[start:end].strip()
            except Exception:
                return None
        return None

    for key, value in paper_specific.items():
        std_key = mapping.get(key)
        target = standard if std_key else extra
        out_key = std_key or key
        if value and (not value.strip().lower() == "inline"):
            target[out_key] = _read_tex_file(value)
        else:
            # Inline extraction for known keys
            inline_content = _extract_inline_for_key(out_key) if std_key else None
            target[out_key] = inline_content if inline_content is not None else value

    return {
        "standard": standard,
        "concept_map": mapping,
        "paper_specific": paper_specific,
        "extra": extra,
    }
