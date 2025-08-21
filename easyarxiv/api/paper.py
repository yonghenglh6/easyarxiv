"""
High-level object API: EasyArxivPaper

Provides features beyond translation: ensure assets, original PDF, simple
metadata, TeX→Markdown, fine-grained structure parsing, and full-paper
Markdown export.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Any

from easyarxiv.config import get_config
# 为了便于测试 patch，所有可 patch 符号经 easyarxiv.paper 暴露
import easyarxiv.paper as _pm

# Optional imports for new features (graceful fallback if missing)
try:  # pragma: no cover - optional
    from easyarxiv.metadata import fetch_metadata, extract_from_source, merge_metadata
except ImportError:  # pragma: no cover
    fetch_metadata = None  # type: ignore
    extract_from_source = None  # type: ignore
    merge_metadata = None  # type: ignore

try:  # pragma: no cover - optional
    from easyarxiv.markdownify import tex_to_markdown as _tex_to_markdown
except ImportError:  # pragma: no cover
    _tex_to_markdown = None  # type: ignore

try:  # pragma: no cover - optional
    from easyarxiv.structure import (
        extract_paper_specific_concepts,
        build_concept_mapping,
        materialize_structure,
        llm_fill_missing_standard,
    )
except ImportError:  # pragma: no cover
    extract_paper_specific_concepts = None  # type: ignore
    build_concept_mapping = None  # type: ignore
    materialize_structure = None  # type: ignore


logger = logging.getLogger("easyarxiv.paper")


@dataclass
class PaperPaths:
    root: Path
    source_dir: Path
    original_pdf: Path
    translated_dir: Path
    artifacts_dir: Path
    merged_markdown: Path


class EasyArxivPaper:
    """High-level paper workspace and operations for a given arXiv id."""

    def __init__(self, arxiv_id: str, cache_dir: Path | str | None = None):
        self.arxiv_id = arxiv_id
        cfg = get_config()
        base = Path(cache_dir) if cache_dir is not None else cfg.base_output_dir
        self.paths = PaperPaths(
            root=Path(base) / arxiv_id,
            source_dir=Path(base) / arxiv_id / "source",
            original_pdf=Path(base) / arxiv_id / "original.pdf",
            translated_dir=Path(base) / arxiv_id / "source_cn",
            artifacts_dir=Path(base) / arxiv_id / "artifacts",
            merged_markdown=Path(base) / arxiv_id / "merged.md",
        )
        self.paths.root.mkdir(parents=True, exist_ok=True)
        self.paths.artifacts_dir.mkdir(parents=True, exist_ok=True)
        self._downloader = _pm.ArxivDownloader()

    # ------------------------------------------------------------------
    # Assets
    # ------------------------------------------------------------------
    def ensure_assets(self) -> None:
        """Ensure source tree and original PDF exist in the workspace."""
        if not self.paths.source_dir.exists():
            logger.info("Source not found. Downloading source...")
            self._downloader.download(self.arxiv_id)
        if not self.paths.original_pdf.exists():
            logger.info("Original PDF not found. Downloading original PDF...")
            self._downloader.download_pdf(self.arxiv_id, self.paths.original_pdf)

    def refresh(self, force: bool = False) -> None:
        """Re-download assets. If force=False, only missing assets are fetched."""
        if force:
            self._downloader.download(self.arxiv_id)
            self._downloader.download_pdf(self.arxiv_id, self.paths.original_pdf)
        else:
            self.ensure_assets()

    def get_original_pdf(self) -> Path:
        self.ensure_assets()
        return self.paths.original_pdf

    def find_main_tex(self) -> Path:
        self.ensure_assets()
        return _pm.find_main_tex_file(self.paths.source_dir)

    # ------------------------------------------------------------------
    # Translation and compilation
    # ------------------------------------------------------------------
    def get_translated_pdf(self, lang: str = "zh") -> Path:
        """Translate to Chinese and compile. `lang` reserved for future use."""
        # 只确保源码存在，不下载原始PDF
        if not self.paths.source_dir.exists():
            logger.info("Source not found. Downloading source...")
            self._downloader.download(self.arxiv_id)
        # 在测试中会 patch translate_directory 与 find_main_tex_file
        _pm.translate_directory(self.paths.source_dir, self.paths.translated_dir)
        main_tex = _pm.find_main_tex_file(self.paths.translated_dir)
        _pm.add_cjk_support(main_tex)
        output_name = f"{self.arxiv_id}_cn.pdf" if lang == "zh" else f"{self.arxiv_id}_{lang}.pdf"
        pdf_path = _pm.compile_pdf(main_tex, output_name)
        _pm.cleanup_temp_files(self.paths.translated_dir)
        # Convenience copy to artifacts
        try:
            artifacts_pdf = self.paths.artifacts_dir / output_name
            if Path(pdf_path) != artifacts_pdf:
                artifacts_pdf.write_bytes(Path(pdf_path).read_bytes())
        except OSError as e:
            logger.warning(f"复制到 artifacts 失败: {e}")
        return Path(pdf_path)

    # ------------------------------------------------------------------
    # Simple metadata
    # ------------------------------------------------------------------
    def get_metadata_simple(self) -> Dict[str, Any]:
        """Fetch basic metadata from arXiv API, with source heuristics fallback."""
        self.ensure_assets()
        primary = None
        fallback = None
        if fetch_metadata:
            try:
                primary = fetch_metadata(self.arxiv_id)
            except Exception:
                primary = None
        if extract_from_source:
            try:
                fallback = extract_from_source(self.paths.source_dir)
            except Exception:
                fallback = None
        if merge_metadata and (primary or fallback):
            return merge_metadata(primary, fallback)  # type: ignore[return-value]
        return {"arxiv_id": self.arxiv_id}

    # ------------------------------------------------------------------
    # TeX → Markdown (single file)
    # ------------------------------------------------------------------
    def tex_to_markdown(self, tex_path: Path | str, *, output_path: Path | None = None) -> Path:
        self.ensure_assets()
        source_root = self.paths.source_dir
        tex_path = Path(tex_path)
        if not tex_path.is_absolute():
            tex_path = source_root / tex_path
        if getattr(_pm, "_tex_to_markdown", None) is None and _tex_to_markdown is None:
            content = tex_path.read_text(encoding="utf-8")
            md = f"```tex\n{content}\n```\n"
            output_path = output_path or tex_path.with_suffix(".md")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(md, encoding="utf-8")
            return output_path
        func = getattr(_pm, "_tex_to_markdown", None) or _tex_to_markdown
        return func(tex_path, root_dir=source_root, output_path=output_path)  # type: ignore[misc]

    # ------------------------------------------------------------------
    # Fine-grained structure parsing (LLM-assisted)
    # ------------------------------------------------------------------
    def parse_structure_fine(self, use_llm: bool = True) -> Dict[str, Any]:
        self.ensure_assets()
        main_tex = self.find_main_tex()
        if extract_paper_specific_concepts is None:
            return {"standard": {}, "concept_map": {}, "paper_specific": {}, "extra": {}}
        specific = extract_paper_specific_concepts(main_tex, use_llm=use_llm, root_dir=self.paths.source_dir)  # type: ignore[misc]
        mapping = build_concept_mapping(specific, use_llm=use_llm) if build_concept_mapping else {}
        structure = (
            materialize_structure(specific, mapping, self.paths.source_dir, main_tex=main_tex)
            if materialize_structure
            else {"standard": {}, "concept_map": mapping, "paper_specific": specific, "extra": {}}
        )
        if llm_fill_missing_standard and use_llm:
            try:
                structure = llm_fill_missing_standard(structure, main_tex, self.paths.source_dir)  # type: ignore[misc]
            except Exception:
                pass
        return structure

    # ------------------------------------------------------------------
    # Whole-paper Markdown
    # ------------------------------------------------------------------
    def to_markdown(self, *, include_figures: bool = True, output_path: Path | None = None) -> Path:
        self.ensure_assets()
        main_tex = self.find_main_tex()
        if _tex_to_markdown is None:
            output = output_path or self.paths.merged_markdown
            return self.tex_to_markdown(main_tex, output_path=output)
        output = output_path or self.paths.merged_markdown
        return _tex_to_markdown(main_tex, root_dir=self.paths.source_dir, output_path=output)  # type: ignore[misc]
