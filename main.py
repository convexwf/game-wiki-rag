# !/usr/bin/python3
# -*- coding: utf-8 -*-
# @Project : rag
# @FileName : main.py
# @Author : convexwf@gmail.com
# @CreateDate : 2025-11-22 11:12
# @UpdateTime : 2025-12-03 16:38

import os
import json
import time

# import requests
import datetime
import random

# import mwparserfromhell
from fetch_fandom_api import fetch_all_pages, fetch_batch_page_contents
from pyquery import PyQuery as pq

SAVE_ROOT = "C:/Users/convexwf/Downloads/datasets"
SAVE_RAW_BASE = "{SAVE_ROOT}/{THEME}/raw"
SAVE_PARSED_BASE = "{SAVE_ROOT}/{THEME}/parsed"


def extract_infobox(wikitext: str):
    wikicode = mwparserfromhell.parse(wikitext)
    templates = wikicode.filter_templates()

    info = {}

    for t in templates:
        name = t.name.strip().lower()

        # 找到 Infobox 开头的模板
        if name.startswith("infobox"):
            for param in t.params:
                key = str(param.name).strip()
                val = str(param.value).strip()
                info[key] = val

    return info

    # """
    # 返回 sections 列表，每个元素：{"header": str, "content": str}
    # 包含 Overview（header="Overview"）和后续 h2/h3 段。
    # """
    # doc = pq(html)
    # root = _find_content_root(doc)

    # # 删除干扰节点
    # for sel in REMOVE_SELECTORS:
    #     root(sel).remove()

    # # Build list of headers (h2/h3) in DOM order
    # headers = list(root.find("h2, h3").items())

    # sections = []

    # # --- Overview: 在第一个 header 之前的所有块级 p/ul/ol
    # if headers:
    #     first_header = headers[0]
    #     # Collect elements before first_header within the root
    #     # PyQuery doesn't have prev_all in same simple way as bs4; use iteration
    #     overview_elems = []
    #     # iterate children of root until we hit first_header
    #     for child in root.children().items():
    #         if child[0] is first_header[0]:
    #             break
    #         # consider paragraphs, lists, blockquotes as content
    #         if pq(child).is_("p, ul, ol, blockquote"):
    #             text = _block_to_text(pq(child))
    #             if text:
    #                 overview_elems.append(text)
    #     if overview_elems:
    #         sections.append(
    #             {"header": "Overview", "content": "\n\n".join(overview_elems)}
    #         )

    # else:
    #     # 如果没有任何 h2/h3，把整个 root 中的 p/ul/ol 当成 Overview
    #     overview_elems = []
    #     for child in root.children().items():
    #         if pq(child).is_("p, ul, ol, blockquote"):
    #             text = _block_to_text(pq(child))
    #             if text:
    #                 overview_elems.append(text)
    #     if overview_elems:
    #         sections.append(
    #             {"header": "Overview", "content": "\n\n".join(overview_elems)}
    #         )
    #     return sections

    # # --- For each header, collect following sibling blocks until next header
    # for h in headers:
    #     header_text = h.text().strip()
    #     content_blocks = []
    #     for sib in h.next_all():
    #         sib_pq = pq(sib)
    #         if sib_pq.is_("h2, h3"):
    #             break
    #         if sib_pq.is_("p, ul, ol, blockquote"):
    #             txt = _block_to_text(sib_pq)
    #             if txt:
    #                 content_blocks.append(txt)
    #     if content_blocks:
    #         sections.append(
    #             {"header": header_text, "content": "\n\n".join(content_blocks)}
    #         )

    # return sections


def extract_clean_text_pq(html: str):
    doc = pq(html)

    # 删除 Infobox、表格、导航条、目录
    for selector in [
        ".portable-infobox",
        ".pi-background",
        ".pi-data",
        "table",
        ".toc",
        ".navbox",
    ]:
        doc(selector).remove()

    sections = []

    # ---------------------------------------------------
    # 1) 解析 Overview：位于第一个 h2/h3 之前的所有 <p>
    # ---------------------------------------------------
    first_header = doc("h2, h3").eq(0)
    overview_ps = []

    # 遍历第一个 header 之前的所有元素
    for elem in first_header.prev_all():
        if pq(elem).is_("p"):
            text = pq(elem).text().strip()
            if text:
                overview_ps.append(text)

    # Overview 在 DOM 中是逆序，需要反转
    overview_ps.reverse()

    if overview_ps:
        sections.append({"header": "Overview", "content": " ".join(overview_ps)})

    # ---------------------------------------------------
    # 2) 按 h2/h3 解析后续段落
    # ---------------------------------------------------
    for h in doc("h2, h3").items():
        header_text = h.text().strip()
        content_texts = []

        for sib in h.next_all():
            if pq(sib).is_("h2, h3"):
                break
            if pq(sib).is_("p"):
                text = pq(sib).text().strip()
                if text:
                    content_texts.append(text)

        if content_texts:
            sections.append({"header": header_text, "content": " ".join(content_texts)})

    return sections


if __name__ == "__main__":

    from settings import SETTINGS

    print(SETTINGS.to_dict())

    # fetch_all_pages("necesse")
    # fetch_all_pages("dinkum")
    # fetch_batch_page_contents("dinkum")

    # page_json_path = os.path.join(
    #     SAVE_RAW_BASE.format(SAVE_ROOT=SAVE_ROOT, THEME="dinkum"),
    #     "pages",
    #     "Airport.json",
    # )
    # with open(page_json_path, "r", encoding="utf-8") as f:
    #     page = json.load(f)

    # wikitext = page.get("content", {}).get("html", "")
    # # print(wikitext)
    # # infobox = parse_portable_infobox(wikitext)
    # # print(infobox)
    # tables = parse_tables(wikitext)
    # with open("tables.json", "w", encoding="utf-8") as f:
    #     json.dump(tables, f, ensure_ascii=False, indent=2)
    # print(tables)
    # # sections = extract_clean_text_pq(wikitext)
    # # print(sections)
    # # infobox = parse_portable_infobox(wikitext)
    # # print(infobox)
