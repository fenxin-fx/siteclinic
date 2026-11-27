"""Availability and performance checks."""

from __future__ import annotations

from ..models import Page, SiteData
from ..registry import make
from .base import header, parse


def run(page: Page, data: SiteData) -> list:
    tree = parse(page.html)
    results = []

    results.append(
        make(
            "http_status",
            passed=200 <= page.status < 300,
            evidence=f"GET {page.url} -> HTTP {page.status}" + (f"\n{page.error}" if page.error else ""),
            applicable=bool(page.status or page.error),
            status=page.status,
        )
    )

    results.append(
        make(
            "response_time",
            passed=page.elapsed_ms <= 800,
            evidence=f"{page.elapsed_ms:.0f} ms",
            applicable=not page.error,
            ms=int(page.elapsed_ms),
        )
    )

    results.append(
        make(
            "redirects",
            passed=len(page.redirects) <= 1,
            evidence="\n".join(page.redirects[:6]),
            applicable=not page.error,
            count=len(page.redirects),
        )
    )

    encoding = header(page, "content-encoding").lower()
    body_kb = len(page.html.encode("utf-8")) / 1024 if page.html else 0
    results.append(
        make(
            "compression",
            passed=any(token in encoding for token in ("gzip", "br", "zstd", "deflate")),
            evidence=f"content-encoding: {encoding or '(none)'}\nhtml: {body_kb:.0f} KB",
            applicable=bool(page.html),
            kb=int(body_kb),
        )
    )

    is_https = page.scheme == "https"
    results.append(
        make(
            "http2",
            passed="2" in page.http_version,
            evidence=page.http_version or "(unknown)",
            applicable=is_https,
        )
    )

    viewport = tree.css_first('meta[name="viewport"]')
    results.append(
        make(
            "viewport",
            passed=viewport is not None,
            evidence="(no viewport meta)" if viewport is None else "viewport meta found",
            applicable=bool(page.html),
        )
    )

    blocking = 0
    for node in tree.css("head script[src]"):
        attrs = node.attributes
        if not any(flag in attrs for flag in ("async", "defer", "type")):
            blocking += 1
    for node in tree.css("head script:not([src])"):
        if "type" not in node.attributes:
            blocking += 1
    results.append(
        make(
            "render_blocking",
            passed=blocking < 2,
            evidence=f"{blocking} synchronous scripts in <head>",
            applicable=bool(page.html),
            count=blocking,
        )
    )

    images = tree.css("img")
    if len(images) >= 4:
        lazy = sum(
            1 for node in images if (node.attributes.get("loading") or "").lower() == "lazy"
        )
        missing = len(images) - lazy
        results.append(
            make(
                "lazy_loading",
                passed=missing < max(4, len(images) * 0.6),
                evidence=f"{missing}/{len(images)} images without loading=lazy",
                count=missing,
            )
        )
    else:
        results.append(make("lazy_loading", passed=True, applicable=False))

    if data.asset_count >= 5:
        mb = data.total_asset_bytes / (1024 * 1024)
        results.append(
            make(
                "page_weight",
                passed=mb <= 2.5,
                evidence=f"{data.asset_count} assets, {mb:.1f} MB",
                mb=round(mb, 1),
                count=data.asset_count,
            )
        )
    else:
        results.append(make("page_weight", passed=True, applicable=False))

    if len(data.pages) >= 2:
        broken = [
            p for p in data.pages if p.error or (p.status and p.status >= 400)
        ]
        evidence = "\n".join(f"{p.url} -> {p.status or p.error}" for p in broken[:5])
        results.append(
            make(
                "broken_links",
                passed=not broken,
                evidence=evidence,
                count=len(broken),
            )
        )
    else:
        results.append(make("broken_links", passed=True, applicable=False, evidence="single page"))

    return results