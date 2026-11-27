"""SEO and metadata checks."""

from __future__ import annotations

import json

from ..models import Page, SiteData
from ..registry import make
from .base import display_width, meta_content, parse, text_of


def _duplicate_pages(data: SiteData) -> dict[str, list[str]]:
    seen: dict[str, list[str]] = {}
    for item in data.pages:
        title = (item.title or "").strip()
        if title:
            seen.setdefault(title, []).append(item.url)
    return {title: urls for title, urls in seen.items() if len(urls) > 1}


def run(page: Page, data: SiteData) -> list:
    tree = parse(page.html)
    results = []

    title_node = tree.css_first("title")
    title = text_of(title_node)
    results.append(
        make(
            "title",
            passed=bool(title),
            evidence=title or "(no <title>)",
            msg_key="title_missing" if not title else None,
        )
    )

    if title:
        width = display_width(title)
        results.append(
            make(
                "title_length",
                passed=20 <= width <= 60,
                evidence=f"width {width}: {title}",
                msg_key="title_short" if width < 20 else ("title_long" if width > 60 else None),
                width=width,
            )
        )
    else:
        results.append(make("title_length", passed=True, applicable=False))

    description = meta_content(tree, name="description")
    results.append(
        make(
            "meta_description",
            passed=bool(description),
            evidence=description[:200] or "(missing)",
            msg_key="description_missing" if not description else None,
        )
    )

    if description:
        width = display_width(description)
        results.append(
            make(
                "meta_description_length",
                passed=70 <= width <= 160,
                evidence=f"width {width}",
                msg_key=(
                    "description_short"
                    if width < 70
                    else ("description_long" if width > 160 else None)
                ),
                width=width,
            )
        )
    else:
        results.append(make("meta_description_length", passed=True, applicable=False))

    headings = [node for node in tree.css("h1")]
    h1_texts = [text_of(node) for node in headings]
    nonempty_h1 = [text for text in h1_texts if text]
    if not nonempty_h1:
        results.append(
            make(
                "h1",
                passed=False,
                evidence=f"{len(headings)} H1 elements, all empty",
                msg_key="h1_missing",
            )
        )
    elif len(nonempty_h1) > 1:
        results.append(
            make(
                "h1",
                passed=False,
                evidence=" | ".join(nonempty_h1[:4]),
                msg_key="h1_multiple",
                count=len(nonempty_h1),
            )
        )
    else:
        results.append(make("h1", passed=True, evidence=nonempty_h1[0]))

    canonical = None
    for node in tree.css("link"):
        rel = (node.attributes.get("rel") or "").lower().split()
        if "canonical" in rel and node.attributes.get("href"):
            canonical = node.attributes["href"]
            break
    results.append(
        make("canonical", passed=bool(canonical), evidence=canonical or "(missing)")
    )

    robots_meta = meta_content(tree, name="robots")
    noindex = "noindex" in robots_meta.lower()
    results.append(
        make(
            "robots_meta",
            passed=not noindex,
            evidence=robots_meta or "(not set)",
            applicable=bool(page.html),
            value=robots_meta or "(not set)",
        )
    )

    required_og = ["og:title", "og:description", "og:image", "og:url"]
    missing_og = [tag for tag in required_og if not meta_content(tree, prop=tag)]
    results.append(
        make(
            "og_tags",
            passed=not missing_og,
            evidence=", ".join(missing_og) or "(complete)",
            missing=", ".join(missing_og),
        )
    )

    html_node = tree.css_first("html")
    lang = (html_node.attributes.get("lang") or "").strip() if html_node else ""
    results.append(make("html_lang", passed=bool(lang), evidence=lang or "(missing)"))

    results.append(
        make(
            "sitemap",
            passed=data.sitemap_status == 200,
            evidence=f"sitemap.xml -> {data.sitemap_status or 'no response'}",
        )
    )

    results.append(
        make(
            "robots_txt",
            passed=bool(data.robots_txt and data.robots_txt.strip()),
            evidence="robots.txt found" if data.robots_txt else "robots.txt not found",
        )
    )

    blocks = []
    for node in tree.css("script"):
        if (node.attributes.get("type") or "").split(";")[0].strip().lower() == "application/ld+json":
            blocks.append(text_of(node))
    if not blocks:
        results.append(
            make("jsonld", passed=False, evidence="(no JSON-LD)", msg_key="jsonld_missing")
        )
    else:
        invalid = 0
        for block in blocks:
            try:
                json.loads(block)
            except (ValueError, TypeError):
                invalid += 1
        results.append(
            make(
                "jsonld",
                passed=invalid == 0,
                evidence=f"{len(blocks)} blocks, {invalid} invalid",
                msg_key="jsonld_invalid" if invalid else None,
                count=invalid,
            )
        )

    duplicates = _duplicate_pages(data)
    if len(data.pages) >= 2:
        total = sum(len(urls) for urls in duplicates.values())
        evidence = "\n".join(
            f"{title[:50]} -> {', '.join(urls[:3])}" for title, urls in list(duplicates.items())[:3]
        )
        results.append(
            make(
                "duplicate_titles",
                passed=not duplicates,
                evidence=evidence,
                count=total,
            )
        )
    else:
        results.append(make("duplicate_titles", passed=True, applicable=False))

    return results