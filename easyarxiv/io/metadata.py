"""
Metadata utilities for EasyArxiv.

Provides simple arXiv API fetching and heuristic extraction from LaTeX source.
This is a minimal, dependency-light implementation to bootstrap the object API.
"""

from __future__ import annotations

import logging
import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, Dict, Any

import requests

logger = logging.getLogger("easyarxiv.metadata")


@dataclass
class PaperMetadata:
    arxiv_id: str
    title: Optional[str] = None
    authors: Optional[list[str]] = None
    affiliations: Optional[list[str]] = None
    abstract: Optional[str] = None
    categories: Optional[list[str]] = None
    published_at: Optional[str] = None
    version: Optional[str] = None


def fetch_metadata(arxiv_id: str) -> Dict[str, Any]:
    """Fetch metadata from arXiv API (Atom feed)."""
    url = f"https://export.arxiv.org/api/query?id_list={arxiv_id}"
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    root = ET.fromstring(resp.text)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    entry = root.find("a:entry", ns)
    if entry is None:
        return {"arxiv_id": arxiv_id}
    title = (entry.findtext("a:title", default="", namespaces=ns) or "").strip()
    abstract = (entry.findtext("a:summary", default="", namespaces=ns) or "").strip()
    authors = [a.findtext("a:name", default="", namespaces=ns) or "" for a in entry.findall("a:author", ns)]
    published = entry.findtext("a:published", default=None, namespaces=ns)
    categories = [c.attrib.get("term", "") for c in entry.findall("a:category", ns)]
    return {
        "arxiv_id": arxiv_id,
        "title": title or None,
        "authors": [x for x in authors if x] or None,
        "abstract": abstract or None,
        "categories": [x for x in categories if x] or None,
        "published_at": published,
    }


def extract_from_source(source_dir: Path) -> Dict[str, Any]:
    """Very lightweight heuristics to extract title/abstract from TeX."""
    from easyarxiv.utils import find_main_tex_file

    main_tex = find_main_tex_file(source_dir)
    text = main_tex.read_text(encoding="utf-8", errors="ignore")
    title = None
    abstract = None

    # naive patterns
    import re

    m = re.search(r"\\title\{(.+?)\}", text, flags=re.DOTALL)
    if m:
        title = m.group(1).strip()

    # Abstract could be environment or section
    m = re.search(r"\\begin\{abstract\}(.+?)\\end\{abstract\}", text, flags=re.DOTALL)
    if m:
        abstract = m.group(1).strip()
    else:
        m = re.search(r"\\section\*?\{Abstract\}(.+?)\\section", text, flags=re.DOTALL | re.IGNORECASE)
        if m:
            abstract = m.group(1).strip()

    return {"title": title, "abstract": abstract}


def merge_metadata(primary: Optional[Dict[str, Any]], fallback: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Merge two metadata dictionaries preferring non-empty primary fields."""
    result: Dict[str, Any] = {}
    for key in {*(primary or {}).keys(), *(fallback or {}).keys()}:
        val = None
        if primary and primary.get(key):
            val = primary[key]
        elif fallback and fallback.get(key):
            val = fallback[key]
        result[key] = val
    return result
