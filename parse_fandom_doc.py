# !/usr/bin/python3
# -*- coding: utf-8 -*-
# @Project : rag
# @FileName : parse_fandom_doc.py
# @Author : convexwf@gmail.com
# @CreateDate : 2025-11-26 19:39
# @UpdateTime : 2025-11-26 19:39


from pyquery import PyQuery as pq
from typing import List, Dict, Any
import json
import os
import datetime

# SAVE_ROOT = "C:/Users/convexwf/Downloads/datasets"
SAVE_ROOT = "data/datasets"
SAVE_RAW_BASE = "{SAVE_ROOT}/{THEME}/raw"
SAVE_PARSED_BASE = "{SAVE_ROOT}/{THEME}/parsed"

# Content container selectors in priority order
CONTENT_SELECTORS = [
    ".mw-parser-output",
    "#mw-content-text",
    ".page-content",
    ".article-content",
    ".page-article__body",
    "article",
]

# Content selectors to remove from the main content
REMOVE_SELECTORS = [
    ".portable-infobox",
    ".pi-background",
    "table",
    ".toc",
    ".navbox",
    ".infobox",
    ".article-ads",
    ".sidebar",
    ".navbox",
    ".references",
    ".mw-revision",
]


def _find_content_root(doc: pq) -> pq:
    """
    Given a PyQuery document, find the main content root element.

    Parameters:
        doc (pq): The PyQuery document object.

    Returns:
        pq: The main content root element.
    """
    for sel in CONTENT_SELECTORS:
        el = doc(sel)
        if len(el) > 0:
            return el.eq(0)
    # Fallback to entire document
    return doc


def _li_text_recursive(item) -> List[str]:
    """
    Recursively extract text from <li> elements, preserving hierarchy.

    Parameters:
        item: The PyQuery item representing the <li> element.

    Returns:
        List[str]: A list of text strings from the <li> elements.
    """
    res = []
    pq_item = pq(item)
    for li in pq_item.find("li").items():
        # Temporarily remove nested lists to get direct text
        nested = li.find("ul, ol")
        nested.remove()
        text = li.text().strip()
        if text:
            res.append(text)
    return res


def _block_to_text(block: pq) -> str:
    """
    Convert a block-level element to readable text.

    Parameters:
        block (pq): The PyQuery block-level element.

    Returns:
        str: The readable text representation of the block.
    """
    if block.is_("p, blockquote"):
        return block.text().strip()
    if block.is_("ul, ol"):
        items = _li_text_recursive(block)
        formatted = "\n".join([f"- {it}" for it in items])
        return formatted
    # Fallback
    return block.text().strip()


def _parse_single_table(table_q: pq) -> dict:
    """
    Extract a single table's structure and content.

    Parameters:
        table_q (pq): The PyQuery object representing the table.

    Returns:
        dict: A dictionary containing headers and rows of the table.
    """

    parsed = {}

    # Extract headers
    headers = []
    for th in table_q.find("thead th").items():
        headers.append(th.text().strip())
    if headers:
        parsed["headers"] = headers

    # Extract rows
    rows = []
    for tr in table_q.find("tbody tr").items():
        row = []
        for td in tr.find("td, th").items():
            cell_text = td.text().strip()
            colspan = int(td.attr("colspan") or 1)
            rowspan = int(td.attr("rowspan") or 1)
            row.append({"text": cell_text, "colspan": colspan, "rowspan": rowspan})
        rows.append(row)
    parsed["rows"] = rows

    return parsed


def extract_clean_sections(html: str) -> List[Dict[str, Any]]:
    """
    Extract clean sections from HTML content using PyQuery.

    Parameters:
        html (str): The HTML content of the page.

    Returns:
        List[Dict[str, Any]]: A list of sections with headers and content.
                              e.g., [{"header": str, "content": str}, ...]
    """
    doc = pq(html)
    root = _find_content_root(doc)

    # Remove unwanted elements
    for sel in REMOVE_SELECTORS:
        root(sel).remove()

    sections = []
    # ---------------------------------------------------
    # 1) Parse Overview: all <p>, <ul>, <ol>, <blockquote> before first h2/h3
    # ---------------------------------------------------
    first_header = root.find("h2, h3").eq(0)
    if first_header.length > 0:
        overview_elems = []
        for child in root.children().items():
            if child[0] is first_header[0]:
                break
            if pq(child).is_("p, ul, ol, blockquote"):
                text = _block_to_text(pq(child))
                if text:
                    overview_elems.append(text)
        if overview_elems:
            sections.append(
                {"header": "Overview", "content": "\n\n".join(overview_elems)}
            )
    else:
        # If no headers, treat all p/ul/ol as Overview
        overview_elems = []
        for child in root.children().items():
            if pq(child).is_("p, ul, ol, blockquote"):
                text = _block_to_text(pq(child))
                if text:
                    overview_elems.append(text)
        if overview_elems:
            sections.append(
                {"header": "Overview", "content": "\n\n".join(overview_elems)}
            )
        return sections

    # ---------------------------------------------------
    # 2) For each h2/h3, collect following <p>, <ul>, <ol>, <blockquote> until next h2/h3
    # ---------------------------------------------------
    headers = list(root.find("h2, h3").items())
    for h in headers:
        header_text = h.text().strip()
        content_blocks = []
        for sib in h.next_all():
            sib_pq = pq(sib)
            if sib_pq.is_("h2, h3"):
                break
            if sib_pq.is_("p, ul, ol, blockquote"):
                txt = _block_to_text(sib_pq)
                if txt:
                    content_blocks.append(txt)
        if content_blocks:
            sections.append(
                {"header": header_text, "content": "\n\n".join(content_blocks)}
            )

    return sections


def parse_portable_infobox(html: str) -> list:
    """
    Parse Portable Infobox from HTML content.

    Parameters:
        html (str): The HTML content of the page.

    Returns:
        list: A list of parsed infoboxes with their fields.
    """
    doc = pq(html)
    infoboxes = doc(".portable-infobox")

    if not infoboxes:
        return []

    infobox_list = []

    for infobox in infoboxes.items():

        info = {}

        # title (if any)
        title = infobox.find(".pi-title").text()
        if title:
            info["title"] = title

        # each field
        fields = []
        for item in infobox.find(".pi-data").items():
            label = item.find(".pi-data-label").text().strip()
            value = item.find(".pi-data-value").text().strip()
            fields.append({"label": label, "value": value})

        info["fields"] = fields
        infobox_list.append(info)

    return infobox_list


def parse_tables(html: str, section_list: list) -> list:
    """
    Parse all tables from HTML content.

    Parameters:
        html (str): The HTML content of the page.
        section_list (list): The list of sections extracted from the page.

    Returns:
        list: A list of parsed tables.
    """
    doc = pq(html)

    results = []

    # For each section, find tables until next h2/h3
    headers = list(doc("h2, h3").items())

    for header in headers:
        section_title = header.text().strip()

        # Iterate through all sibling nodes after the header
        for sib in header.next_all():

            sib_q = pq(sib)

            # If encounter next h2/h3 -> end current section
            if sib_q.is_("h2, h3"):
                break

            if sib_q.is_("table"):

                parsed_table = _parse_single_table(sib_q)

                results.append(
                    {
                        "section": section_title,
                        "section_index": section_list.index(section_title),
                        "table": parsed_table,
                    }
                )

    return results


def process_and_save_page(page_json: dict, out_dir: str) -> None:
    """
    Process a single page's JSON content and save parsed results.

    Parameters:
        page_json (dict): The JSON content of the page.
        out_dir (str): The output directory to save parsed results.
    """
    theme = page_json.get("theme")
    title = page_json.get("title")
    url = page_json.get("url")
    pageid = page_json.get("pageid")
    revid = page_json.get("revid")
    fetched_at = page_json.get("fetched_at")
    parsed_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    html = page_json.get("content", {}).get("html", "")

    os.makedirs(os.path.join(out_dir, "infobox"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "tables"), exist_ok=True)
    os.makedirs(os.path.join(out_dir, "sections"), exist_ok=True)
    base_indo_dict = (
        {
            "theme": theme,
            "title": title,
            "url": url,
            "pageid": pageid,
            "revid": revid,
            "fetched_at": fetched_at,
            "parsed_at": parsed_at,
        },
    )

    sections = extract_clean_sections(html)
    section_titles = [section["header"] for section in sections]
    with open(
        os.path.join(
            out_dir, "sections", f"{title.replace('/', '_').replace(' ', '_')}.json"
        ),
        "w+",
        encoding="utf-8",
    ) as f:
        json.dump(
            {
                **base_indo_dict,
                "content": {"sections": sections},
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    infoboxes = parse_portable_infobox(html)
    with open(
        os.path.join(
            out_dir, "infobox", f"{title.replace('/', '_').replace(' ', '_')}.json"
        ),
        "w+",
        encoding="utf-8",
    ) as f:
        json.dump(
            {
                **base_indo_dict,
                "content": {"infobox": infoboxes},
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    tables = parse_tables(html, section_titles)
    with open(
        os.path.join(
            out_dir, "tables", f"{title.replace('/', '_').replace(' ', '_')}.json"
        ),
        "w+",
        encoding="utf-8",
    ) as f:
        json.dump(
            {
                **base_indo_dict,
                "content": {"tables": tables},
            },
            f,
            ensure_ascii=False,
            indent=2,
        )


def parse_page_content(theme: str):

    save_theme_dir = SAVE_RAW_BASE.format(SAVE_ROOT=SAVE_ROOT, THEME=theme)
    metadata_dir = os.path.join(save_theme_dir, "metadata")
    page_content_dir = os.path.join(save_theme_dir, "pages")

    # Check if metadata directory exists
    if not os.path.exists(metadata_dir):
        print(f"Metadata directory does not exist: {metadata_dir}")
        return

    with open(f"{metadata_dir}/page_list.json", "r", encoding="utf-8") as f:
        page_list_data = json.load(f)
    page_list = page_list_data["pages"]
    for title in page_list:
        file_path = os.path.join(
            page_content_dir, f"{title.replace('/', '_').replace(' ', '_')}.json"
        )
        if not os.path.exists(file_path):
            print(f"✘ Page content file does not exist: {file_path}")
            continue
        try:
            print(f"Processing page: {title}")
            with open(file_path, "r", encoding="utf-8") as f:
                page_json = json.load(f)
            process_and_save_page(
                page_json=page_json,
                out_dir=SAVE_PARSED_BASE.format(SAVE_ROOT=SAVE_ROOT, THEME=theme),
            )
        except Exception as e:
            print(f"✘ Failed to process page {title}: {e}")


if __name__ == "__main__":
    # page_json_path = os.path.join(
    #     SAVE_RAW_BASE.format(SAVE_ROOT=SAVE_ROOT, THEME="dinkum"),
    #     "pages",
    #     "Airport.json",
    # )
    # with open(page_json_path, "r", encoding="utf-8") as f:
    #     page = json.load(f)

    # process_and_save_page(
    #     page_json=page,
    #     out_dir=SAVE_PARSED_BASE.format(SAVE_ROOT=SAVE_ROOT, THEME="dinkum"),
    # )

    # sample_html = page.get("content", {}).get("html", "")
    # sections = extract_clean_sections_pq(sample_html)
    # print(json.dumps(sections, ensure_ascii=False, indent=2))

    # sections = extract_clean_sections(sample_html)
    # with open("sections.json", "w", encoding="utf-8") as f:
    #     json.dump(sections, f, ensure_ascii=False, indent=2)

    parse_page_content(theme="dinkum")
