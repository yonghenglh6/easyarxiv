## EasyArxiv Architecture and Developer Guide

### What this project does
- Manage a per-paper workspace for arXiv papers: download sources and original PDF, cache, parse, transform, translate, and compile
- Provide a high-level object `EasyArxivPaper` with multiple features; Chinese PDF translation is only one of them

### Core object: `EasyArxivPaper`
- Constructor: `EasyArxivPaper(arxiv_id: str, cache_dir: PathLike = ./outputs)`
  - On first use, ensures the per-paper workspace exists under `<cache_dir>/<id>/`
  - Lazily downloads and caches both source tarball (extracted) and the original PDF
- Key paths under `<cache_dir>/<id>/`:
  - `source/` original extracted LaTeX project
  - `original.pdf` original PDF from arXiv
  - `source_cn/` translated LaTeX source (optional)
  - `artifacts/` derived outputs (e.g., compiled PDFs, merged Markdown)

### Paper lifecycle (high-level)
1. Ensure assets
   - Download source tarball and extract to `source/`
   - Download original PDF to `original.pdf`
2. Discover main file with heuristics (`find_main_tex_file`)
3. Optional features (independent, callable on demand)
   - Chinese translation to `source_cn/` and compile to `artifacts/<id>_cn.pdf`
   - Simple metadata fetch (title, authors, categories, etc.)
   - TeX to Markdown conversion for a single file
   - Fine-grained structure parsing across the project using heuristics + LLM
   - Whole-paper Markdown export by converting and merging sources

### Public Python API (proposed)
- Workspace and assets
  - `paper.ensure_assets() -> None` download source and original PDF if missing
  - `paper.refresh(force: bool = False) -> None` re-download and/or clear caches
  - `paper.find_main_tex() -> Path` locate main `.tex`
  - `paper.get_original_pdf() -> Path` ensure and return `original.pdf`

- Translation and compilation
  - `paper.get_translated_pdf(lang: str = "zh") -> Path` translate to `source_cn/`, inject CJK, compile, return PDF path

- Metadata (simple structured parsing)
  - `paper.get_metadata_simple() -> PaperMetadata` fetch from arXiv API / arxiv-dl / source

- TeX to Markdown
  - `paper.tex_to_markdown(tex_path: Path | str, *, output_path: Path | None = None) -> Path` convert one `.tex` to `.md`

- Fine-grained structure parsing (LLM-assisted)
  - `paper.parse_structure_fine(use_llm: bool = True) -> PaperStructure`
    - Extract paper-specific concepts from `main.tex` (values can be content snippets or relative paths)
    - Build mapping from paper-specific concepts to fixed common concepts
    - Unmappable concepts are preserved under `extra`

- Whole-paper Markdown
  - `paper.to_markdown(*, include_figures: bool = True, output_path: Path | None = None) -> Path` convert and merge into a single Markdown

### Data model
- `PaperMetadata`
  - `arxiv_id: str`
  - `title: str`
  - `authors: list[str]`
  - `affiliations: list[str] | None`
  - `abstract: str | None`
  - `categories: list[str] | None`
  - `published_at: datetime | None`
  - `version: str | None`

- `PaperStructure`
  - `standard: dict[str, str | list[str]]` fixed common concepts and their content or file references. Typical keys include:
    - `title`, `authors`, `affiliations`, `abstract`, `introduction`, `related_work`, `method`, `experiments`, `results`, `discussion`, `conclusion`, `appendix`, `acknowledgements`, `references`
  - `concept_map: dict[str, str]` mapping from paper-specific concept name to standard concept name (e.g., `intro` -> `introduction`)
  - `paper_specific: dict[str, str]` the raw concepts extracted from the paper (values may be inline content or relative file paths)
  - `extra: dict[str, str]` concepts that cannot be mapped to the fixed set

### Per-paper workspace layout
- For a paper id X (e.g., `2506.09995`), under `<cache_dir>` (default `./outputs`):
  - `<cache_dir>/X/source/`          original extracted source
  - `<cache_dir>/X/original.pdf`     original arXiv PDF
  - `<cache_dir>/X/source_cn/`       translated LaTeX source (if created)
  - `<cache_dir>/X/artifacts/`       generated outputs (PDFs, Markdown, logs)
  - `<cache_dir>/X/merged.md`        whole-paper Markdown (if created)

### Key modules and responsibilities
- `easyarxiv/config.py`
  - `EasyArxivConfig`: global runtime configuration
  - Important fields (selected):
    - `base_output_dir: Path = ./outputs` (per-paper cache root)
    - `workers: int = 16`
    - `log_level: int = logging.INFO`
    - Translation: `max_chunk_size = 30000`, `translation_timeout = 30.0`
    - LaTeX: `latex_engine = pdflatex`, `latex_interaction = nonstopmode`
    - Cleanup: `cleanup_temp_files = True`, `keep_source = False`
  - `get_config()`, `update_config(...)` ensure dirs exist and normalize paths

- `easyarxiv/downloader.py`
  - `ArxivDownloader.download_source(arxiv_id, dest_dir)` -> Path to `source/`
  - `ArxivDownloader.download_pdf(arxiv_id, dest_path)` -> Path to `original.pdf`
  - Clears the per-paper directory before extraction if requested

- `easyarxiv/metadata.py`
  - `fetch_metadata(arxiv_id) -> PaperMetadata` via arXiv API (and optional `arxiv-dl` fallback)
  - `extract_from_source(source_dir) -> Partial[PaperMetadata]` heuristic extraction from `.tex`
  - `merge_metadata(primary, fallback) -> PaperMetadata`

- `easyarxiv/markdownify.py`
  - `tex_to_markdown(tex_path, root_dir=None) -> MarkdownDoc`
  - Handles macros, inline math, figures, citations best-effort

- `easyarxiv/structure.py`
  - `extract_paper_specific_concepts(main_tex, use_llm=True) -> dict[str, str]`
  - `build_concept_mapping(paper_specific: dict, use_llm=True) -> dict[str, str]`
  - `materialize_structure(paper_specific, mapping, root_dir) -> PaperStructure`
  - May call `agi_utils.query_v2` for concept extraction and mapping

- `easyarxiv/translator.py`
  - Translate `.tex` files to Chinese; copy non-tex assets to `source_cn/`
  - Prefer OpenAI SDK; optional `agi_utils` fallback

- `easyarxiv/compiler.py`
  - `LatexCompiler.compile(tex_file, output_name=None)` with multi-pass and biblio handling
  - Moves final PDFs into `artifacts/` when appropriate

- `easyarxiv/utils.py`
  - `find_main_tex_file(...)`, `add_cjk_support(...)`, `cleanup_temp_files(...)`

- `easyarxiv/paper.py` (new)
  - `EasyArxivPaper` class orchestrating all features listed in the Public API

- `easyarxiv/core.py` (legacy pipeline)
  - `EasyArxivProcessor` retained for backward-compatible CLI pipeline

- `easyarxiv/cli.py`
  - Entrypoint `easyarxiv` continues to support the legacy translation pipeline
  - Future subcommands may expose `EasyArxivPaper` features directly

### Environment variables
- Translation backends
  - `OPENAI_API_KEY` (required for OpenAI backend)
  - Optional: `OPENAI_BASE_URL`, `OPENAI_MODEL` (e.g., `gpt-4o-mini`)
  - Optional: `AGI_UTILS_MODEL`, `AGI_UTILS_API_KEY` if using `agi_utils.query_v2`

### Typical usage
- Python (object API):
```python
from easyarxiv.paper import EasyArxivPaper

paper = EasyArxivPaper(arxiv_id="2506.09995", cache_dir="./outputs")

# 1) Ensure assets (source + original PDF)
paper.ensure_assets()
pdf_path = paper.get_original_pdf()

# 2) Simple metadata
meta = paper.get_metadata_simple()

# 3) Convert a specific TeX file to Markdown
md_one = paper.tex_to_markdown(paper.find_main_tex())

# 4) Fine-grained structure parsing (LLM-assisted)
structure = paper.parse_structure_fine(use_llm=True)

# 5) Whole-paper Markdown
md_all = paper.to_markdown()

# Optional: Chinese translated PDF
pdf_cn = paper.get_translated_pdf()
```

- CLI (legacy translation pipeline):
```bash
easyarxiv 2506.09995 -v --no-cleanup --keep-source
```

### Cleanup behavior
- Always removes LaTeX aux files in translated trees if `cleanup_temp_files=True`
- Source directory removal is conservative (under `base_output_dir` only)
- Original source and PDF are cached; `refresh(force=True)` can re-download

### Structured parsing details
- Step 1: Extract paper-specific concepts from `main.tex`
  - Example (values can be inline content or relative paths):
    - `title: "Scaling Laws for ..."`
    - `introduction: sections/intro.tex`
    - `method_overview: sections/method_overview.tex`
    - `training_details: sections/appendix/training.tex`
- Step 2: Build mapping to fixed common concepts
  - Example mapping:
    - `intro -> introduction`
    - `method_overview -> method`
    - `training_details -> appendix`
- Step 3: Materialize `PaperStructure`
  - Resolve file references to content; preserve unmapped concepts under `extra`
  - Store `concept_map` for programmatic access; e.g., `paper.introduction` uses the mapping

### Project structure (selected)
- `easyarxiv/` core package modules
- `easyarxiv/paper.py` new high-level object API
- `easyarxiv/metadata.py`, `easyarxiv/markdownify.py`, `easyarxiv/structure.py` new parsing/conversion modules
- `tests/` pytest suite
- `examples/` usage samples
- `outputs/` per-paper workspace (git-ignored)

### Design notes and invariants
- All artifacts for a paper are colocated under `<cache_dir>/<id>/`
- Translation is optional and independent of other features
- Compiled PDFs and merged Markdown live in `artifacts/` or paper root as noted
- Config is global; object APIs respect global defaults but allow overrides
- Downloader and compilers are idempotent over a cleaned run

### Release checklist (quick)
- Update `README.md` for the `EasyArxivPaper` object API
- Verify tests: `pytest -q`
- Build and check distribution:
```bash
python -m build
twine check dist/*
```
- Tag and publish as desired

### Troubleshooting
- PDF shows tofu/missing glyphs: ensure CJK injection ran; try `xelatex`
- Bibliography unresolved: multi-pass runs automatically; verify `.bib` exists
- Translation skipped: set `OPENAI_API_KEY` or configure `agi_utils`
