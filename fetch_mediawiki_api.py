# !/usr/bin/python3
# -*- coding: utf-8 -*-
# @Project : rag
# @FileName : fetch_mediawiki_api.py
# @Author : convexwf@gmail.com
# @CreateDate : 2025-12-02 15:52
# @UpdateTime : 2025-12-03 16:38

import os
import json
import time
import requests
import datetime
import random
from settings import SETTINGS, get_theme_metadata_path


def connect_mediawiki_api(url: str, params: dict) -> dict:
    """
    Connect to MediaWiki API with retries.

    Parameters:
        url (str): The API endpoint URL.
        params (dict): The query parameters.

    Returns:
        dict: The JSON response from the API.
    """
    for attempt in range(SETTINGS.NETWORK.connect_max_retry):
        try:
            response = requests.get(
                url, params=params, timeout=SETTINGS.NETWORK.connect_timeout_sec
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(
                f"⚠ API request error, retry {attempt+1}/{SETTINGS.NETWORK.connect_max_retry}: {e}"
            )
        finally:
            time.sleep(random.uniform(0.1, 1.0))  # Random sleep to avoid rate limiting
    raise Exception("✘ Failed to fetch API after retries.")


def fetch_all_pages(theme: str) -> None:
    """
    Fetch all pages for a given theme and save metadata and raw content.

    Parameters:
        theme (str): The theme/subdomain to fetch pages from.
    """
    URL_SETTINGS = SETTINGS.get(theme).WIKI_URLS

    url = URL_SETTINGS.api_endpoint
    metadata_dir = get_theme_metadata_path(theme)

    print(f"Connecting to Fandom API at: {url}")

    params = {
        "action": "query",
        "list": "allpages",
        "aplimit": "max",
        "format": "json",
    }

    pages = []
    continue_token = None

    while True:
        if continue_token:
            params.update(continue_token)

        data = connect_mediawiki_api(url, params)

        batch = [p["title"] for p in data["query"]["allpages"]]
        pages.extend(batch)

        print(f"Fetched {len(batch)} pages, total so far: {len(pages)}")

        if "continue" in data:
            continue_token = data["continue"]
        else:
            break

    # Save page list
    save_data = {
        "theme": theme,
        "url": url,
        "total_pages": len(pages),
        "pages": pages,
        "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    with open(f"{metadata_dir}/page_list.json", "w", encoding="utf-8") as f:
        json.dump(save_data, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    theme = "necesse"
    fetch_all_pages(theme)
