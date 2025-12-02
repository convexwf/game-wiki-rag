# !/usr/bin/python3
# -*- coding: utf-8 -*-
# @Project : rag
# @FileName : fetch_mediawiki_api.py
# @Author : convexwf@gmail.com
# @CreateDate : 2025-12-02 15:52
# @UpdateTime : 2025-12-02 15:52

import os
import json
import time
import requests
import datetime
import random
from config import settings, get_api_endpoint, get_page_api_url


def connect_mediawiki_api(url: str, params: dict) -> dict:
    """
    Connect to MediaWiki API with retries.

    Parameters:
        url (str): The API endpoint URL.
        params (dict): The query parameters.

    Returns:
        dict: The JSON response from the API.
    """
    for attempt in range(settings.default.connect_max_retry):
        try:
            response = requests.get(
                url, params=params, timeout=settings.default.connect_timeout_sec
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(
                f"⚠ API request error, retry {attempt+1}/{settings.default.connect_max_retry}: {e}"
            )
        finally:
            time.sleep(random.uniform(0.1, 1.0))  # Random sleep to avoid rate limiting
    raise Exception("✘ Failed to fetch API after retries.")


# Default: try to get theme-specific wiki url mapping from settings
def get_mediawiki_api_url(
    theme: str | None = None, subdomain: str | None = None
) -> str:
    """Return the full MediaWiki API URL for a given theme or subdomain.

    Priority:
    1. explicit `subdomain` -> build using template
    2. theme-specific URL in `settings.wiki_urls`
    3. settings.default_theme mapping
    4. fallback template
    """
    # 1: explicit subdomain
    if subdomain:
        return f"https://{subdomain}/w/api.php"

    # 2 & 3: from settings (prefer explicit API endpoint from config)
    theme_to_use = (
        theme or os.environ.get("RAG_THEME") or getattr(settings, "default_theme", None)
    )
    if subdomain:
        return f"https://{subdomain}/w/api.php"

    if theme_to_use:
        ep = get_api_endpoint(theme_to_use)
        if ep:
            return ep

    # fallback to a template that callers can format
    return "https://{SUBDOMAIN}/w/api.php"


# Backwards-compatible module-level constant (may contain template)
MEDIAWIKI_API_BASE = get_mediawiki_api_url()
