"""
Compatibility shim for `easyarxiv.downloader` expected by tests.
Re-exports downloader APIs from `easyarxiv.io.downloader`.
""" 

from __future__ import annotations

from .io.downloader import (
    ArxivDownloader,
    download_paper,
    download_pdf,
)

__all__ = [
    "ArxivDownloader",
    "download_paper",
    "download_pdf",
]
