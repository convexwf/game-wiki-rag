# !/usr/bin/python3
# -*- coding: utf-8 -*-
# @Project : rag
# @FileName : parse_mediawiki_doc.py
# @Author : convexwf@gmail.com
# @CreateDate : 2025-12-10 11:36
# @UpdateTime : 2025-12-10 11:36

from pyquery import PyQuery as pq
from typing import List, Dict, Any
import json
import os
import datetime
from settings import SETTINGS, get_theme_parsed_path, get_theme_raw_pages_path
import mwparserfromhell


def _extract_infobox_from_wikicode(
    wikicode: mwparserfromhell.wikicode.Wikicode,
) -> List[Dict[str, Any]]:
    """
    Extract infobox data from the given Wikicode.

    Parameters:
        wikicode (mwparserfromhell.wikicode.Wikicode): The parsed Wikicode of a page.

    Returns:
        Dict[str, Any]: A dictionary containing infobox key-value pairs.
    """
    infobox_list = []
    for template in wikicode.filter_templates():
        if template.name.lower().strip().startswith("infobox"):
            infobox_data = {}
            for param in template.params:
                key = str(param.name).strip()
                value = str(param.value).strip()
                infobox_data[key] = value
            infobox_list.append(infobox_data)
    return infobox_list


def _extract_table_from_wikicode(
    wikicode: mwparserfromhell.wikicode.Wikicode,
) -> List[List[Dict[str, Any]]]:
    """
    Extract tables from the given Wikicode.

    Parameters:
        wikicode (mwparserfromhell.wikicode.Wikicode): The parsed Wikicode of a page.

    Returns:
        List[List[Dict[str, Any]]]: A list of tables, each represented as a list of rows (dictionaries).
    """
    table_list = []
    for table in wikicode.filter_tags():
        if table.tag == "table":
            rows = []
            for row in table.contents.filter_tags():
                if row.tag == "tr":
                    cells = []
                    for cell in row.contents.filter_tags():
                        if cell.tag in ["td", "th"]:
                            cells.append(str(cell.contents).strip())
                    if cells:
                        rows.append(cells)
            if rows:
                table_list.append(rows)
    return table_list


def parse_mediawiki_content(theme: str, title: str) -> List[Dict[str, Any]]:
    """
    Parse MediaWiki content into structured sections.

    Parameters:
        theme (str): The theme/subdomain.
        title (str): The title of the page to parse.

    Returns:
        List[Dict[str, Any]]: A list of sections with titles and content.
    """

    page_content_dir = get_theme_raw_pages_path(theme)
    page_raw_path = os.path.join(page_content_dir, f"{title.replace(' ', '_')}.json")

    with open(page_raw_path, "r", encoding="utf-8") as fp:
        page_json = json.load(fp)

    wikitext = page_json.get("content", {}).get("wikitext", "")
    wikicode = mwparserfromhell.parse(wikitext)

    infoboxes = _extract_infobox_from_wikicode(wikicode)
    print(f"Extracted {len(infoboxes)} infobox(es) from page '{title}'.")
    print(json.dumps(infoboxes, indent=2, ensure_ascii=False))

    tables = _extract_table_from_wikicode(wikicode)
    print(f"Extracted {len(tables)} table(s) from page '{title}'.")
    print(json.dumps(tables, indent=2, ensure_ascii=False))

    # sections = []
    # current_section = {"title": "Introduction", "content": ""}

    # for node in wikicode.nodes:
    #     if isinstance(node, mwparserfromhell.nodes.heading.Heading):
    #         if current_section["content"]:
    #             sections.append(current_section)
    #         current_section = {"title": str(node.title).strip(), "content": ""}
    #     else:
    #         current_section["content"] += str(node).strip() + "\n"

    # if current_section["content"]:
    #     sections.append(current_section)

    # return sections


if __name__ == "__main__":
    theme = "necesse"
    title = "AND Gate"
    sections = parse_mediawiki_content(theme, title)
