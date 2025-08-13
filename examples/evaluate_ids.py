import argparse
import json
import sys
from pathlib import Path
from typing import List

from easyarxiv.paper import EasyArxivPaper
from easyarxiv.structure import essential_keys


def compute_tex_total_chars(source_dir: Path) -> int:
    total = 0
    for p in source_dir.rglob("*.tex"):
        try:
            total += len(p.read_text(encoding="utf-8", errors="ignore"))
        except Exception:
            pass
    return total


def evaluate_one(arxiv_id: str, cache_dir: Path, use_llm: bool = True) -> dict:
    paper = EasyArxivPaper(arxiv_id=arxiv_id, cache_dir=cache_dir)
    paper.ensure_assets()

    # Structure
    structure = paper.parse_structure_fine(use_llm=use_llm)
    std = structure.get("standard", {}) or {}
    std_hit = len(set(std.keys()) & set(essential_keys))
    struct_ratio = round(std_hit / max(1, len(essential_keys)), 4)

    # Markdown coverage (approximate)
    md_path = paper.to_markdown()
    try:
        md_len = len(Path(md_path).read_text(encoding="utf-8", errors="ignore"))
    except Exception:
        md_len = 0
    total_tex_len = compute_tex_total_chars(paper.paths.source_dir)
    coverage_ratio = round(min(1.0, md_len / max(1, total_tex_len)), 4)

    return {
        "arxiv_id": arxiv_id,
        "structure_success_ratio": struct_ratio,
        "standard_keys_found": std_hit,
        "markdown_coverage_ratio": coverage_ratio,
        "markdown_path": str(md_path),
        "original_pdf": str(paper.get_original_pdf()),
    }


def main(ids: List[str], cache_dir: str, use_llm: bool = True):
    cache = Path(cache_dir)
    results = []
    for pid in ids:
        try:
            res = evaluate_one(pid, cache, use_llm=use_llm)
        except Exception as e:
            res = {"arxiv_id": pid, "error": str(e)}
        results.append(res)
        print(json.dumps(res, ensure_ascii=False))
    # Summary
    valid = [r for r in results if 'error' not in r]
    if valid:
        avg_struct = sum(r['structure_success_ratio'] for r in valid) / len(valid)
        avg_cover = sum(r['markdown_coverage_ratio'] for r in valid) / len(valid)
        summary = {
            "count": len(valid),
            "avg_structure_success_ratio": round(avg_struct, 4),
            "avg_markdown_coverage_ratio": round(avg_cover, 4),
        }
        print("SUMMARY:\n" + json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("ids", nargs="+", help="arXiv IDs to evaluate")
    parser.add_argument("--cache_dir", default="./outputs", help="Cache/output dir")
    parser.add_argument("--no-llm", action="store_true", help="Disable LLM for structure parsing")
    args = parser.parse_args()
    main(args.ids, args.cache_dir, use_llm=not args.no_llm)
