# !/usr/bin/python3
# -*- coding: utf-8 -*-
# @Project : rag
# @FileName : settings.py
# @Author : convexwf@gmail.com
# @CreateDate : 2025-12-03 16:38
# @UpdateTime : 2025-12-10 11:36

"""
Central configuration utilities for the RAG project.

This module loads Dynaconf settings once and provides helper functions
to derive filesystem paths and theme-specific API URL templates.

Design goals (industry-recommended):
- Centralize settings loading in one module.
- Provide small, well-tested helpers to derive paths rather than composing
  strings throughout the codebase.
- Prefer explicit Python-side composition over complex in-file interpolation.
"""

import os
from typing import Optional
import dynaconf


def load_config() -> dynaconf.Dynaconf:
    ENV = os.environ.get("PROJ_ENV", "DEV").upper()
    common_config_path = os.path.abspath(f"config/settings.default.toml")
    env_config_path = os.path.abspath(f"config/settings.{ENV.lower()}.toml")

    settings = dynaconf.Dynaconf(
        envvar_prefix="PROJ",
        settings_files=common_config_path,
        includes=env_config_path,
        environments=False,
        load_dotenv=True,
        ENVVAR_PREFIX_FOR_DYNACONF="PROJ_",
        merge_enabled=True,
    )

    settings.ENV = ENV
    print(settings.to_dict())

    return settings


def _settings_as_dict() -> dict:
    """Return Dynaconf settings as a plain dict for safe lookups."""
    try:
        return SETTINGS.as_dict()
    except Exception:
        # fallback: try casting to dict
        return dict(SETTINGS)


SETTINGS = load_config()


def get_root_path() -> str:
    """
    Return the configured storage root path.

    Falls back to environment variable `ROOT_PATH` or current working directory.
    """
    # prefer explicit storage.root_path in settings
    root_path = SETTINGS.storage.root_path
    return os.path.expanduser(root_path)


def join_root(*parts: str) -> str:
    """
    Join `parts` to the configured root path and return a normalized path.
    """
    return os.path.normpath(os.path.join(get_root_path(), *parts))


def ensure_dir(path: str) -> str:
    """
    Ensure that the directory at `path` exists.
    Creates parent directories as needed.
    """
    os.makedirs(path, exist_ok=True)
    return path


def get_theme_metadata_path(theme: str) -> str:
    """
    Return path where metadata for `theme` are stored.

    Convention used in this repo: <root>/<theme>/metadata
    """
    return ensure_dir(join_root(theme, "raw", "metadata"))


def get_theme_raw_pages_path(theme: str) -> str:
    """
    Return path where raw pages for `theme` are stored.

    Convention used in this repo: <root>/<theme>/raw/pages
    """
    return ensure_dir(join_root(theme, "raw", "pages"))


def get_theme_parsed_path(theme: str, section: Optional[str] = None) -> str:
    """
    Return path where parsed data for `theme` are stored.

    Convention used in this repo: <root>/<theme>/parsed/<section>
    If `section` is None, returns the base parsed directory.
    """
    base_path = join_root(theme, "parsed")
    if section:
        base_path = os.path.join(base_path, section)
    return ensure_dir(base_path)


__all__ = [
    "SETTINGS",
    "get_root_path",
    "get_theme_metadata_path",
    "get_theme_raw_pages_path",
    "get_theme_parsed_path",
]
