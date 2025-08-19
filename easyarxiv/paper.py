"""Public object API: re-export EasyArxivPaper and its dependencies for tests."""

from .api.paper import EasyArxivPaper, PaperPaths  # primary API

# Re-export symbols used in tests for patching（直连新分层模块）
from .io.downloader import ArxivDownloader  # noqa: F401
from .latex.translator import translate_directory  # noqa: F401
from .utils import find_main_tex_file, add_cjk_support, cleanup_temp_files  # noqa: F401
from .latex.compiler import compile_pdf  # noqa: F401
try:  # optional
    from .conversion.markdownify import tex_to_markdown as _tex_to_markdown  # noqa: F401
except Exception:  # pragma: no cover
    _tex_to_markdown = None  # type: ignore

__all__ = [
    "EasyArxivPaper",
    "PaperPaths",
    # for tests
    "ArxivDownloader",
    "translate_directory",
    "find_main_tex_file",
    "add_cjk_support",
    "cleanup_temp_files",
    "compile_pdf",
    "_tex_to_markdown",
]
