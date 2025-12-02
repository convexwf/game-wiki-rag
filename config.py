# !/usr/bin/python3
# -*- coding: utf-8 -*-
# @Project : rag
# @FileName : config.py
# @Author : convexwf@gmail.com
# @CreateDate : 2025-12-02 15:52
# @UpdateTime : 2025-12-02 15:52

"""Central configuration utilities for the RAG project.

This module loads Dynaconf settings once and provides helper functions
to derive filesystem paths and theme-specific API URL templates.

Design goals (industry-recommended):
- Centralize settings loading in one module.
- Provide small, well-tested helpers to derive paths rather than composing
  strings throughout the codebase.
- Prefer explicit Python-side composition over complex in-file interpolation.
"""
from __future__ import annotations

import os
from typing import Optional
from dynaconf import Dynaconf

# Load dynaconf settings from repo root `settings.toml`
BASE_DIR = os.path.dirname(__file__)
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.toml")

settings = Dynaconf(settings_files=[SETTINGS_FILE])


def get_root_path() -> str:
    """Return the configured storage root path.

    Falls back to environment variable `ROOT_PATH` or current working directory.
    """
    # prefer explicit storage.root_path in settings
    try:
        root = settings.storage.root_path
    except Exception:
        root = None

    root = root or os.environ.get("ROOT_PATH") or os.getcwd()
    return os.path.expanduser(root)


def join_root(*parts: str) -> str:
    """Join `parts` to the configured root path and return a normalized path."""
    return os.path.normpath(os.path.join(get_root_path(), *parts))


def get_theme_raw_pages_path(theme: str) -> str:
    """Return path where raw pages for `theme` are stored.

    Convention used in this repo: <root>/<theme>/raw/pages
    """
    return join_root(theme, "raw", "pages")


def get_theme_parsed_section_path(theme: str, section: str) -> str:
    """Return path for parsed outputs for a given `section` (infobox/tables/sections)."""
    return join_root(theme, "parsed", section)


def _settings_as_dict() -> dict:
    """Return Dynaconf settings as a plain dict for safe lookups."""
    try:
        return settings.as_dict()
    except Exception:
        # fallback: try casting to dict
        return dict(settings)


def get_api_endpoint(theme: str) -> Optional[str]:
    """Return the API endpoint (e.g. https://.../api.php) for a theme if configured.

    Looks for several common locations in `settings.toml` to be robust:
    - `[<theme>.wiki_urls].api_endpoint`
    - `[<theme>.wiki_urls].page_api_endpoint` (will return the api endpoint if set)
    - `[default.wiki_urls].<theme>` (legacy mapping)
    """
    cfg = _settings_as_dict()

    # try theme specific section like {theme}.wiki_urls
    theme_section = cfg.get(theme, {}) if isinstance(cfg, dict) else {}
    wiki_section = (
        theme_section.get("wiki_urls") if isinstance(theme_section, dict) else None
    )
    if isinstance(wiki_section, dict):
        ep = wiki_section.get("api_endpoint") or wiki_section.get("page_api_endpoint")
        if ep:
            return ep

    # fallback: default.wiki_urls mapping (older style)
    default_wiki = (
        cfg.get("default", {}).get("wiki_urls")
        if isinstance(cfg.get("default", {}), dict)
        else None
    )
    if isinstance(default_wiki, dict):
        # mapping like { 'dinkum': 'https://...' }
        mapped = default_wiki.get(theme)
        if mapped:
            return mapped

    # last resort: None
    return None


def get_page_api_url(theme: str, page_title: Optional[str] = None) -> Optional[str]:
    """Return a full page URL (not API) based on `page_api_endpoint` template in settings.

    Example templates supported in `settings.toml`:
      page_api_endpoint = "https://dinkum.fandom.com/wiki/{page_title}"

    If `page_title` is provided and template contains `{page_title}`, it will be formatted.
    """
    cfg = _settings_as_dict()
    theme_section = cfg.get(theme, {}) if isinstance(cfg, dict) else {}
    wiki_section = (
        theme_section.get("wiki_urls") if isinstance(theme_section, dict) else None
    )

    template = None
    if isinstance(wiki_section, dict):
        template = wiki_section.get("page_api_endpoint") or wiki_section.get(
            "api_endpoint"
        )

    if not template:
        # try default wiki_urls mapping style
        default_wiki = (
            cfg.get("default", {}).get("wiki_urls")
            if isinstance(cfg.get("default", {}), dict)
            else None
        )
        if isinstance(default_wiki, dict):
            template = default_wiki.get(theme)

    if not template:
        return None

    if page_title and "{page_title}" in template:
        return template.format(page_title=page_title)
    return template


__all__ = [
    "settings",
    "get_root_path",
    "join_root",
    "get_theme_raw_pages_path",
    "get_theme_parsed_section_path",
    "get_api_endpoint",
    "get_page_api_url",
]
