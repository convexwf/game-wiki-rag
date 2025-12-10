# !/usr/bin/python3
# -*- coding: utf-8 -*-
# @Project : rag
# @FileName : fetch_mediawiki_api.py
# @Author : convexwf@gmail.com
# @CreateDate : 2025-12-02 15:52
# @UpdateTime : 2025-12-10 11:36

import os
import json
import time
import requests
import datetime
import random
from settings import SETTINGS, get_theme_metadata_path, get_theme_raw_pages_path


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


def fetch_page_content(theme: str, title: str) -> dict:
    """
    Fetch the wikitext content of a single page with retries.

    Parameters:
        theme (str): The theme/subdomain.
        title (str): The title of the page.

    Returns:
        dict: The JSON response containing the page content.
    """
    URL_SETTINGS = SETTINGS.get(theme).WIKI_URLS
    url = URL_SETTINGS.api_endpoint
    page_content_dir = get_theme_raw_pages_path(theme)

    params = {
        "action": "parse",
        "page": title,
        "prop": "wikitext|text|categories|links|templates|images|revid",
        "redirects": True,
        "format": "json",
        "formatversion": 2,
    }
    page_content = connect_mediawiki_api(url, params)

    save_data = {
        "theme": theme,
        "title": title,
        "url": url,
        "pageid": page_content.get("parse", {}).get("pageid"),
        "revid": page_content.get("parse", {}).get("revid"),
        "fetched_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "content": {
            "wikitext": page_content.get("parse", {}).get("wikitext"),
            "html": page_content.get("parse", {}).get("text"),
        },
        "metadata": {
            "categories": page_content.get("parse", {}).get("categories"),
            "links": page_content.get("parse", {}).get("links"),
            "templates": page_content.get("parse", {}).get("templates"),
            "images": page_content.get("parse", {}).get("images"),
        },
    }

    with open(
        f"{page_content_dir}/{title.replace('/', '_').replace(' ', '_')}.json",
        "w",
        encoding="utf-8",
    ) as f:
        json.dump(save_data, f, ensure_ascii=False, indent=2)


def batch_fetch_page_contents(theme: str) -> None:
    """
    Fetch contents for a batch of pages. Supports resuming from failures.

    Parameters:
        theme (str): The theme/subdomain.
    """
    metadata_dir = get_theme_metadata_path(theme)
    page_content_dir = get_theme_raw_pages_path(theme)

    with open(f"{metadata_dir}/page_list.json", "r", encoding="utf-8") as f:
        page_list_data = json.load(f)

    page_list = page_list_data["pages"]
    for title in page_list:
        file_path = (
            f"{page_content_dir}/{title.replace('/', '_').replace(' ', '_')}.json"
        )
        if os.path.exists(file_path):
            print(f"✔ Page already fetched: {title}")
            continue
        try:
            print(f"Fetching page: {title}")
            fetch_page_content(theme, title)
        except Exception as e:
            print(f"✘ Failed to fetch page {title}: {e}")


if __name__ == "__main__":
    theme = "necesse"
    # fetch_all_pages(theme)
    # fetch_batch_page_contents(theme)
    fetch_page_content(theme, "Crypt Vampire")
