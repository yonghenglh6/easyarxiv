# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

### Development and Testing
```bash
# Run tests
python tests/run_tests.py          # Full test suite
python tests/run_tests.py quick    # Quick tests only
python tests/run_tests.py coverage # Tests with coverage report
pytest tests/                      # Direct pytest

# Code quality
black easyarxiv/ tests/            # Format code
flake8 easyarxiv/ tests/           # Lint
mypy easyarxiv/                    # Type checking

# Build and install
pip install -e .                   # Development install
python -m build                    # Build package
pip install -e ".[dev]"            # Install with dev dependencies
pip install -e ".[llm]"            # Install with LLM dependencies
```

### CLI Usage
```bash
# Main CLI commands (subcommand-based)
easyarxiv ensure_assets 2308.02324 -d ./outputs
easyarxiv original_pdf 2308.02324
easyarxiv translate_to_cn 2308.02324 -o paper_cn.pdf
easyarxiv to_markdown 2308.02324 --out merged.md
easyarxiv parse_structure 2308.02324            # With LLM
easyarxiv parse_structure 2308.02324 --no-llm   # Without LLM
```

## Architecture

### Core Object: EasyArxivPaper
The main API is built around `EasyArxivPaper` which manages a per-paper workspace:
- Constructor: `EasyArxivPaper(arxiv_id: str, cache_dir: PathLike = "./outputs")`
- Workspace structure under `<cache_dir>/<arxiv_id>/`:
  - `source/` - original extracted LaTeX project
  - `original.pdf` - original PDF from arXiv
  - `source_cn/` - translated LaTeX source (if generated)
  - `artifacts/` - compiled outputs (PDFs, merged Markdown)

### Key Features
1. **Asset Management**: Download and cache source code and original PDF
2. **Translation**: Translate LaTeX files to Chinese with CJK support injection
3. **Compilation**: Compile translated LaTeX to PDF with multi-pass support
4. **Structure Parsing**: Extract paper structure with optional LLM assistance
5. **Markdown Conversion**: Convert single TeX files or entire papers to Markdown
6. **Metadata Extraction**: Get paper metadata from arXiv API and source heuristics

### Module Responsibilities

#### Core Modules
- `easyarxiv/paper.py` - Main `EasyArxivPaper` class orchestrating all features
- `easyarxiv/config.py` - Global configuration management
- `easyarxiv/utils.py` - Utility functions (find main tex, CJK support, cleanup)
- `easyarxiv/exceptions.py` - Custom exception classes

#### IO and Downloads
- `easyarxiv/io/downloader.py` - ArXiv paper downloading
- `easyarxiv/io/metadata.py` - Metadata extraction from arXiv API and source

#### LaTeX Processing
- `easyarxiv/latex/translator.py` - LaTeX translation using OpenAI/agi_utils
- `easyarxiv/latex/compiler.py` - LaTeX compilation with pdflatex/xelatex

#### Conversion and Analysis
- `easyarxiv/conversion/markdownify.py` - TeX to Markdown conversion
- `easyarxiv/structure/analyzer.py` - Structure parsing with LLM assistance

#### CLI and Legacy
- `easyarxiv/cli/app.py` - Subcommand-based CLI interface
- `easyarxiv/api/paper.py` - API wrapper functionality

### Data Models
- `PaperMetadata` - arxiv_id, title, authors, abstract, categories, etc.
- `PaperStructure` - standard concepts, concept mapping, paper-specific concepts, extra unmapped concepts

### Environment Variables
```bash
# Translation (OpenAI)
export OPENAI_API_KEY="your-api-key"
export OPENAI_BASE_URL="https://api.openai.com/v1"  # Optional
export OPENAI_MODEL="gpt-4o-mini"                   # Optional

# LLM for structure parsing (agi_utils)
export AGI_UTILS_API_KEY="..."                      # If using agi_utils.query_v2
export AGI_UTILS_MODEL="..."                        # Optional
```

### Dependencies
- **System**: LaTeX distribution (pdflatex/xelatex), network access
- **Python**: 3.9+, requests (core), openai (translation), pytest/black/flake8/mypy (dev)
- **Optional**: agi_utils for structure parsing LLM features

### Package Structure
- Uses both `setup.py` and `pyproject.toml` for packaging
- Entry point: `easyarxiv = "easyarxiv.cli:main"`
- Development dependencies in `[project.optional-dependencies]`
- Testing with pytest, formatting with black, linting with flake8, typing with mypy

## Development Notes

### Testing
- Test files follow `test_*.py` pattern in `tests/` directory
- Use `tests/run_tests.py` for comprehensive test execution with reporting
- Coverage reports generated with `pytest-cov`
- Tests include import validation, configuration, utilities, and end-to-end workflows

### Code Style
- Black formatting with 88-character line length
- Type hints enforced with mypy
- flake8 linting for code quality

### Workspace Management
- All paper artifacts colocated under `<cache_dir>/<arxiv_id>/`
- Idempotent operations - safe to re-run downloads and compilation
- Configurable cleanup behavior for temporary files

### Translation Pipeline
1. Download source tarball and extract to `source/`
2. Discover main TeX file using heuristics
3. Translate TeX files to `source_cn/` directory
4. Inject CJK/xeCJK support for Chinese text
5. Compile with LaTeX engine to generate Chinese PDF

### Structure Parsing
- Extract paper-specific concepts from main.tex
- Map to standard concepts (title, abstract, introduction, method, etc.)
- Preserve unmappable concepts in `extra` field
- Optional LLM assistance for better extraction and mapping