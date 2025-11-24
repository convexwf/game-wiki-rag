# !/usr/bin/python3
# -*- coding: utf-8 -*-
# @Project : rag
# @FileName : main.py
# @Author : convexwf@gmail.com
# @CreateDate : 2025-11-22 11:12
# @UpdateTime : 2025-11-24 11:26

import os
import json
import time
import requests
import datetime
import random

FANDOM_API_BASE = "https://{SUBDOMAIN}.fandom.com/api.php"
FANDOM_PAGE_BASE = "https://{SUBDOMAIN}.fandom.com/wiki/{TITLE}"

CONNECT_MAX_RETRY = 3
CONNECT_TIMEOUT_SEC = 10

SAVE_ROOT = "C:/Users/convexwf/Downloads/datasets"
SAVE_RAW_BASE = "{SAVE_ROOT}/{THEME}/raw"


def connect_mediawiki_api(url: str, params: dict) -> dict:
    """
    Connect to MediaWiki API with retries.

    Parameters:
        url (str): The API endpoint URL.
        params (dict): The query parameters.

    Returns:
        dict: The JSON response from the API.
    """
    for attempt in range(CONNECT_MAX_RETRY):
        try:
            response = requests.get(url, params=params, timeout=CONNECT_TIMEOUT_SEC)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"⚠ API request error, retry {attempt+1}/{CONNECT_MAX_RETRY}: {e}")
        finally:
            time.sleep(random.uniform(0.1, 1.0))  # Random sleep to avoid rate limiting
    raise Exception("✘ Failed to fetch API after retries.")


def fetch_all_pages(theme: str) -> None:
    """
    Fetch all pages for a given theme and save metadata and raw content.

    Parameters:
        theme (str): The theme/subdomain to fetch pages from.
    """
    url = FANDOM_API_BASE.format(SUBDOMAIN=theme)

    save_theme_dir = SAVE_RAW_BASE.format(SAVE_ROOT=SAVE_ROOT, THEME=theme)
    metadata_dir = os.path.join(save_theme_dir, "metadata")
    os.makedirs(metadata_dir, exist_ok=True)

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
    url = FANDOM_API_BASE.format(SUBDOMAIN=theme)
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
        "url": FANDOM_PAGE_BASE.format(SUBDOMAIN=theme, TITLE=title.replace(" ", "_")),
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

    save_theme_dir = SAVE_RAW_BASE.format(SAVE_ROOT=SAVE_ROOT, THEME=theme)
    page_content_dir = os.path.join(save_theme_dir, "pages")
    os.makedirs(page_content_dir, exist_ok=True)

    with open(
        f"{page_content_dir}/{title.replace('/', '_').replace(' ', '_')}.json",
        "w",
        encoding="utf-8",
    ) as f:
        json.dump(save_data, f, ensure_ascii=False, indent=2)


def fetch_batch_page_contents(theme: str) -> None:
    """
    Fetch contents for a batch of pages. Supports resuming from failures.

    Parameters:
        theme (str): The theme/subdomain.
    """
    save_theme_dir = SAVE_RAW_BASE.format(SAVE_ROOT=SAVE_ROOT, THEME=theme)
    metadata_dir = os.path.join(save_theme_dir, "metadata")
    page_content_dir = os.path.join(save_theme_dir, "pages")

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
    # fetch_all_pages("dinkum")
    fetch_batch_page_contents("dinkum")
