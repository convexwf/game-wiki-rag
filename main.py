# !/usr/bin/python3
# -*- coding: utf-8 -*-
# @Project : rag
# @FileName : main.py
# @Author : convexwf@gmail.com
# @CreateDate : 2025-11-22 11:12
# @UpdateTime : 2025-11-25 13:11

import os
import json
import time
import requests
import datetime
import random
import mwparserfromhell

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


from pyquery import PyQuery as pq


def parse_portable_infobox(html: str):
    doc = pq(html)
    infobox = doc(".portable-infobox")

    if not infobox:
        return None

    result = {}

    # 标题（如果有）
    title = infobox.find(".pi-title").text()
    if title:
        result["title"] = title

    # 每一个字段
    fields = []
    for item in infobox.find(".pi-data").items():
        label = item.find(".pi-data-label").text().strip()
        value = item.find(".pi-data-value").text().strip()

        fields.append({"label": label, "value": value})

    result["fields"] = fields

    return result


def parse_tables(html: str):
    doc = pq(html)
    tables = []

    for table in doc("table").items():
        parsed_table = parse_single_table(table)
        if parsed_table:
            tables.append(parsed_table)

    return tables


def parse_single_table(table):
    result = []

    # 处理表头
    headers = [cell.text().strip() for cell in table.find("thead th").items()]
    if headers:
        result.append(headers)

    # 处理内容
    for row in table.find("tbody tr").items():
        cells = []
        for cell in row.find("td, th").items():
            text = cell.text().strip()
            colspan = int(cell.attr("colspan") or 1)
            rowspan = int(cell.attr("rowspan") or 1)

            cells.append({"text": text, "colspan": colspan, "rowspan": rowspan})

        result.append(cells)

    return {"headers": result[0], "rows": result[1:]}


if __name__ == "__main__":
    # fetch_all_pages("dinkum")
    # fetch_batch_page_contents("dinkum")

    page_json_path = os.path.join(
        SAVE_RAW_BASE.format(SAVE_ROOT=SAVE_ROOT, THEME="dinkum"),
        "pages",
        "Airport.json",
    )
    with open(page_json_path, "r", encoding="utf-8") as f:
        page = json.load(f)

    wikitext = page.get("content", {}).get("html", "")
    # print(wikitext)
    infobox = parse_portable_infobox(wikitext)
    print(infobox)
    tables = parse_tables(wikitext)
    print(tables)
