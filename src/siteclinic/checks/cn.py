"""China-specific checks: ICP filing, Baidu metadata, CJK punctuation."""

from __future__ import annotations

from ..models import Page, SiteData
from ..registry import make
from .base import CJK_PUNCT_RE, ICP_RE, body_text, meta_content, parse, text_of

BAIDU_META_NAMES = {"applicable-device", "mobile-agent", "mobileagent", "renderer"}


def run(page: Page, data: SiteData) -> list:
    tree = parse(page.html)
    text = body_text(tree)
    results = []
    applicable = data.is_chinese

    icp_match = ICP_RE.search(text)
    results.append(
        make(
            "icp_record",
            passed=icp_match is not None,
            evidence=(icp_match.group(0).strip() if icp_match else "(not found)"),
            applicable=applicable,
        )
    )

    baidu = ""
    for node in tree.css("meta"):
        name = (node.attributes.get("name") or "").lower()
        if name in BAIDU_META_NAMES and (node.attributes.get("content") or ""):
            baidu = f'{name}={node.attributes.get("content")}'
            break
    results.append(
        make(
            "baidu_mobile",
            passed=bool(baidu),
            evidence=baidu or "(no mobile meta)",
            applicable=applicable,
        )
    )

    if applicable:
        title = text_of(tree.css_first("title"))
        description = meta_content(tree, name="description")
        haystack = f"{title} {description} {text[:3000]}"
        matches = list(CJK_PUNCT_RE.finditer(haystack))
        snippets = []
        for match in matches[:3]:
            start = max(0, match.start() - 8)
            snippets.append(haystack[start : match.end() + 8].strip())
        results.append(
            make(
                "cjk_punctuation",
                passed=len(matches) < 3,
                evidence="\n".join(snippets) or "(clean)",
                count=len(matches),
            )
        )
    else:
        results.append(make("cjk_punctuation", passed=True, applicable=False))

    return results