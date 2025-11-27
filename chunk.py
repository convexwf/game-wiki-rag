# !/usr/bin/python3
# -*- coding: utf-8 -*-
# @Project : rag
# @FileName : chunk.py
# @Author : convexwf@gmail.com
# @CreateDate : 2025-11-27 21:55
# @UpdateTime : 2025-11-27 21:55

import os
import json
import time
import requests
import datetime
import random
import re
from typing import Optional, List, Dict, Any

SAVE_ROOT = "data/datasets"
SAVE_PARSED_BASE = "{SAVE_ROOT}/{THEME}/parsed"
SAVE_EMBEDDING_BASE = "{SAVE_ROOT}/{THEME}/embedding"

MAX_CHUNK_TOKENS = 400


def _clean_text(text: str) -> str:
    """
    Clean and normalize text by removing extra whitespace and normalizing line breaks.
    1. Replace non-breaking spaces with regular spaces.
    2. Replace CRLF and CR with LF.
    3. Collapse multiple newlines into double newlines to preserve paragraph breaks.
    4. Collapse multiple spaces into a single space.
    5. Trim leading and trailing whitespace.
    6. If input is None, return an empty string.

    Args:
        text (str): The input text to be cleaned.

    Returns:
        str: The cleaned and normalized text.
    """
    if text is None:
        return ""
    _WS_RE = re.compile(r"\s+")
    _NBSP_RE = re.compile(r"\u00a0")
    # normalize NBSP and whitespace, keep newlines to detect lists
    text = _NBSP_RE.sub(" ", text)
    # replace CRLF with \n, collapse multiple spaces but preserve double-newline blocks
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # unify multiple newlines to double-newline as paragraph separator
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    # collapse inner multi-spaces
    text = _WS_RE.sub(" ", text)
    return text.strip()


def _parse_cell_to_list(cell_text: str) -> List[str]:
    """
    Parse cell text into a list of strings by splitting on double newlines or single newlines with numbers.

    Args:
        cell_text (str): The text content of the cell.

    Returns:
        List[str]: A list of strings obtained by splitting the cell text.
    """
    if len(cell_text) == 0:
        return []
    # First normalize
    cell_text = cell_text.replace("\xa0", " ")
    # Split on double newlines or single newline with numbers
    # Prefer splitting by newline
    lines = [
        ln.strip()
        for ln in re.split(r"\n+',?\s*|\n\n+',?\s*|\n',?\s*", cell_text)
        if ln.strip()
    ]
    # If above is too aggressive/keeps entire block, fallback split by newline
    if len(lines) == 1 and "\n" in cell_text:
        lines = [ln.strip() for ln in cell_text.splitlines() if ln.strip()]
    return lines


def _normalize_number_like(num_str: Optional[str]) -> str:
    """
    Normalize number-like strings by removing commas and converting to int if possible.
    Args:
        num_str (Optional[str]): The input number-like string.

    Returns:
        str: The normalized string representation of the number.
    """
    # remove commas and other grouping characters
    if num_str is None:
        return ""
    num_str = num_str.strip()
    num_str = num_str.replace(",", "")
    # optional: convert to int when possible
    if re.fullmatch(r"-?\d+", num_str):
        return str(int(num_str))
    return num_str


def _split_long_text(text: str, max_tokens: int) -> list:
    # Split into sentences while keeping sentence-ending punctuation
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]

    current_chunk = ""
    split_chunk_list = []

    for sentence in sentences:
        if not sentence:
            continue

        # If single sentence is longer than limit, split it into fixed-size parts
        if len(sentence) > max_tokens:
            # flush existing chunk first
            if current_chunk:
                split_chunk_list.append(current_chunk.strip())
                current_chunk = ""

            # slice the long sentence into pieces
            for i in range(0, len(sentence), max_tokens):
                part = sentence[i : i + max_tokens].strip()
                if not part:
                    continue
                split_chunk_list.append(part)
            continue

        # Normal accumulation
        extra_space = 1 if current_chunk else 0
        if len(current_chunk) + extra_space + len(sentence) <= max_tokens:
            if current_chunk:
                current_chunk += " " + sentence
            else:
                current_chunk = sentence
        else:
            # flush current chunk
            split_chunk_list.append(current_chunk.strip())
            current_chunk = sentence

    # flush any remaining chunk
    if current_chunk:
        split_chunk_list.append(current_chunk.strip())

    return split_chunk_list


def convert_text_to_chunks(section_list: list, title: str) -> list:
    source_type = "text"

    chunk_list = []

    for section_index, section in enumerate(section_list):
        header = section.get("header", "")
        content = section.get("content", "")

        # Split into paragraphs: one or more blank lines separate paragraphs
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n+", content) if p.strip()]

        for para_index, para in enumerate(paragraphs):
            if len(para) == 0:
                continue

            if len(para) <= MAX_CHUNK_TOKENS:
                chunk = {
                    "source_type": source_type,
                    "section_header": header,
                    "section_index": section_index,
                    "paragraph_index": para_index,
                    "chunk_id": f"{title}-{source_type}-{len(chunk_list):04d}",
                    "chunk_index": len(chunk_list),
                    "chunk_size": len(para),
                    "content": para,
                }
                chunk_list.append(chunk)
                continue

            split_chunks = _split_long_text(para, MAX_CHUNK_TOKENS)
            for split_chunk in split_chunks:
                chunk = {
                    "source_type": source_type,
                    "section_header": header,
                    "section_index": section_index,
                    "paragraph_index": para_index,
                    "chunk_id": f"{title}-{source_type}-{len(chunk_list):04d}",
                    "chunk_index": len(chunk_list),
                    "chunk_size": len(split_chunk),
                    "content": split_chunk,
                }
                chunk_list.append(chunk)
    return chunk_list


def convert_infobox_to_chunks(infobox_list: list, title: str) -> list:
    source_type = "infobox"

    chunk_list = []

    for infobox_index, infobox in enumerate(infobox_list):
        infobox_title = infobox.get("title", "")
        fields = infobox.get("fields", [])
        for field in fields:
            field_label = field.get("label", "")
            field_value = field.get("value", "").replace("\n\n", "\n").strip()
            content = f"{field_label}: {field_value}"
            chunk = {
                "source_type": source_type,
                "field_label": field_label,
                "field_value": field_value,
                "infobox_title": infobox_title,
                "infobox_index": infobox_index,
                "chunk_id": f"{title}-{source_type}-{len(chunk_list):04d}",
                "chunk_index": len(chunk_list),
                "chunk_size": len(content),
                "content": content,
            }
            chunk_list.append(chunk)
    return chunk_list


def convert_tables_to_chunks(table_list: list, title: str) -> list:
    source_type = "table"

    chunk_list = []

    for table_index, table in enumerate(table_list):
        section_header = table.get("section", "")
        section_index = table.get("section_index", -1)
        table_object = table.get("table", {})
        rows = table_object.get("rows", [])

        if len(rows) == 0 or len(rows[0]) <= 1:
            continue

        # assume first row is column headers
        header_row = rows[0]
        headers = [_clean_text(cell.get("text", "")) for cell in header_row]
        # data rows start after header row
        data_rows = rows[1:]

        # create a summary chunk for the table
        summary_content = f"Table under section '{section_header}' with {len(data_rows)} rows. Columns: {', '.join(headers)}."
        summary_chunk = {
            "source_type": source_type,
            "section": section_header,
            "section_index": section_index,
            "table_index": table_index,
            "chunk_type": "table_summary",
            "col_labels": headers,
            "content": summary_content,
            "chunk_id": f"{title}-table-{table_index}-summary",
        }
        chunk_list.append(summary_chunk)

        # iterate data rows
        for row_idx, row in enumerate(data_rows):
            # extract texts aligned to headers (assume same length)
            cell_texts = [_clean_text(cell.get("text", "")) for cell in row]
            # ensure length equal to headers
            ncols = max(len(headers), len(cell_texts))
            # pad lists
            while len(headers) < ncols:
                headers.append(f"col_{len(headers)}")
            while len(cell_texts) < ncols:
                cell_texts.append("")

            # build kv map
            kv = {}
            for i in range(ncols):
                key = headers[i]
                val = cell_texts[i]
                # special normalization for numeric-like columns (like Town Debt)
                if re.search(r"^\s*[\d,]+\s*$", val):
                    val = _normalize_number_like(val)
                kv[key] = val

            # primary row sentence: join key: value
            parts = []
            for k, v in kv.items():
                if v:
                    parts.append(f"{k}: {v}")
            row_sentence = "; ".join(parts)

            # maybe split long row_sentence if necessary
            sentences = _split_long_text(row_sentence, MAX_CHUNK_TOKENS)

            # push each sentence as a separate chunk
            for si, sentence in enumerate(sentences):
                chunk_list.append(
                    {
                        "source_type": source_type,
                        "section": section_header,
                        "section_index": section_index,
                        "table_index": table_index,
                        "row_index": row_idx,
                        "col_labels": headers,
                        "chunk_type": "table_row",
                        "content": sentence,
                        "kv": kv,
                        "chunk_id": f"{title}-table-{table_index}-row-{row_idx}-part-{si}",
                    }
                )
    return chunk_list


def extract_chunks_from_page(theme: str, title: str) -> list:
    save_parsed_dir = SAVE_PARSED_BASE.format(SAVE_ROOT=SAVE_ROOT, THEME=theme)

    save_parsed_sections_path = os.path.join(
        save_parsed_dir, "sections", f"{title.replace('/', '_').replace(' ', '_')}.json"
    )
    save_parsed_infobox_path = os.path.join(
        save_parsed_dir, "infobox", f"{title.replace('/', '_').replace(' ', '_')}.json"
    )
    save_parsed_tables_path = os.path.join(
        save_parsed_dir, "tables", f"{title.replace('/', '_').replace(' ', '_')}.json"
    )

    chunk_list = []
    if os.path.exists(save_parsed_sections_path):
        with open(save_parsed_sections_path, "r", encoding="utf-8") as f:
            sections_json = json.load(f).get("content", {})
        text_chunks = convert_text_to_chunks(sections_json.get("sections", []), title)
        chunk_list.extend(text_chunks)
    if os.path.exists(save_parsed_infobox_path):
        with open(save_parsed_infobox_path, "r", encoding="utf-8") as f:
            infobox_json = json.load(f).get("content", {})
        infobox_chunks = convert_infobox_to_chunks(
            infobox_json.get("infobox", []), title
        )
        chunk_list.extend(infobox_chunks)
    if os.path.exists(save_parsed_tables_path):
        with open(save_parsed_tables_path, "r", encoding="utf-8") as f:
            tables_json = json.load(f).get("content", {})
        table_chunks = convert_tables_to_chunks(tables_json.get("tables", []), title)
        chunk_list.extend(table_chunks)
    with open("sample_page_chunks.json", "w", encoding="utf-8") as fp:
        json.dump(chunk_list, fp, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    # Example usage
    # sample_page_path = os.path.join(SAVE_ROOT, "dinkum/parsed/sections/Airport.json")
    # with open(sample_page_path, "r", encoding="utf-8") as f:
    #     page_json = json.load(f)

    # title = page_json.get("title", "")

    # text_chunks = convert_text_to_chunks(
    #     page_json.get("content", {}).get("sections", []), title
    # )
    # infobox_chunks = convert_infobox_to_chunks(
    #     page_json.get("content", {}).get("infoboxes", []), title
    # )

    # with open("sample_page_chunks.json", "w", encoding="utf-8") as f:
    #     json.dump(infobox_chunks, f, ensure_ascii=False, indent=2)
    extract_chunks_from_page("dinkum", "Airport")
