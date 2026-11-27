"""Small helpers shared by the check modules."""

from __future__ import annotations

import re
import unicodedata

from selectolax.lexbor import LexborHTMLParser as HTMLParser

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
ICP_RE = re.compile(r"(?:[\u4e00-\u9fa5]{1,2})?\s*ICP\s*[备证]?\s*\d{4,}\s*号?", re.IGNORECASE)
CJK_PUNCT_RE = re.compile(r"[\u4e00-\u9fff][,.;:!?]|[,.;:!?][\u4e00-\u9fff]")


def parse(html: str) -> HTMLParser:
    return HTMLParser(html or "")


def text_of(node) -> str:
    if node is None:
        return ""
    return (node.text(separator=" ", strip=True) or "").strip()


def meta_content(tree: HTMLParser, *, name: str | None = None, prop: str | None = None) -> str:
    key = "name" if name else "property"
    target = (name or prop or "").lower()
    if not target:
        return ""
    for node in tree.css("meta"):
        attrs = node.attributes
        if (attrs.get(key) or "").lower() == target:
            return (attrs.get("content") or "").strip()
    return ""


def header(page, name: str) -> str:
    return (page.headers.get(name.lower()) or "").strip()


def display_width(text: str) -> int:
    width = 0
    for ch in text or "":
        width += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return width


def cjk_count(text: str) -> int:
    return len(CJK_RE.findall(text or ""))


def body_text(tree: HTMLParser) -> str:
    if tree.body is None:
        return ""
    return tree.body.text(separator=" ", strip=True) or ""


def is_chinese_page(tree: HTMLParser) -> bool:
    html_node = tree.css_first("html")
    lang = ((html_node.attributes.get("lang") or "") if html_node else "").lower()
    return lang.startswith("zh") or cjk_count(body_text(tree)) >= 60


def has_attr(node, name: str) -> bool:
    return name in node.attributes