"""Async crawler: main page, same-origin subpages, robots/sitemap, asset sizes, TLS."""

from __future__ import annotations

import asyncio
import socket
import ssl
import time
from datetime import datetime, timezone
from urllib.parse import urldefrag, urljoin, urlparse

import httpx
from selectolax.lexbor import LexborHTMLParser as HTMLParser

from .checks.base import is_chinese_page, parse, text_of
from .models import Page, SiteData

DEFAULT_UA = "SiteClinic/0.1 (+https://github.com/fenxin-fx/siteclinic)"
MAX_ASSETS = 30
SKIP_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif", ".svg", ".webp", ".avif", ".ico",
    ".pdf", ".zip", ".rar", ".7z", ".mp4", ".mp3", ".wav", ".css", ".js",
    ".xml", ".txt", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".woff", ".woff2", ".ttf", ".eot",
}


def normalize_url(raw: str) -> str:
    url = (raw or "").strip()
    if not url:
        raise ValueError("empty URL")
    if "://" not in url:
        url = "https://" + url
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(f"unsupported URL: {raw}")
    return url


def _error_text(exc: Exception) -> str:
    name = type(exc).__name__
    detail = str(exc).strip()
    return f"{name}: {detail}" if detail else name


def _origin(url: str) -> str:
    parsed = urlparse(url)
    return f"{parsed.scheme}://{parsed.netloc}"


def _same_origin(url: str, base: str) -> bool:
    a, b = urlparse(url), urlparse(base)
    return a.netloc.lower() == b.netloc.lower() and a.scheme in ("http", "https")


def _collect_links(tree: HTMLParser, base: str) -> list[str]:
    seen: list[str] = []
    for node in tree.css("a[href]"):
        href = (node.attributes.get("href") or "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
            continue
        target = urldefrag(urljoin(base, href))[0]
        if not _same_origin(target, base):
            continue
        parsed = urlparse(target)
        if any(parsed.path.lower().endswith(ext) for ext in SKIP_EXTENSIONS):
            continue
        if target.rstrip("/") == base.rstrip("/") or target in seen:
            continue
        seen.append(target)
    return seen


def _collect_assets(tree: HTMLParser, base: str) -> list[str]:
    urls: list[str] = []

    def add(value: str | None) -> None:
        if not value:
            return
        value = value.strip().split(",")[0].strip().split(" ")[0]
        if not value or value.startswith("data:"):
            return
        target = urljoin(base, value)
        if target not in urls:
            urls.append(target)

    for node in tree.css("img"):
        add(node.attributes.get("src"))
        add(node.attributes.get("srcset"))
    for node in tree.css("script[src]"):
        add(node.attributes.get("src"))
    for node in tree.css("link"):
        rel = (node.attributes.get("rel") or "").lower()
        if "stylesheet" in rel:
            add(node.attributes.get("href"))
    return urls[:MAX_ASSETS]


def _cert_days_left(url: str) -> int | None:
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        return None
    context = ssl.create_default_context()
    try:
        with (
            socket.create_connection((parsed.hostname, parsed.port or 443), timeout=5) as sock,
            context.wrap_socket(sock, server_hostname=parsed.hostname) as tls,
        ):
            cert = tls.getpeercert()
        expires = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z")
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        return (expires - now).days
    except (OSError, ssl.SSLError, ValueError, KeyError, TypeError):
        return None


async def _fetch_meta(client: httpx.AsyncClient, origin: str) -> tuple[str | None, int | None]:
    async def get(path: str) -> httpx.Response | None:
        try:
            return await client.get(origin + path, timeout=8.0)
        except httpx.HTTPError:
            return None

    robots, sitemap = await asyncio.gather(get("/robots.txt"), get("/sitemap.xml"))
    robots_text = None
    if robots is not None and robots.status_code == 200:
        robots_text = (robots.text or "")[:100_000]
    sitemap_status = sitemap.status_code if sitemap is not None else None
    return robots_text, sitemap_status


async def _fetch_page(client: httpx.AsyncClient, url: str, sem: asyncio.Semaphore) -> Page:
    async with sem:
        started = time.perf_counter()
        try:
            resp = await client.get(url)
        except httpx.HTTPError as exc:
            return Page(url=url, error=_error_text(exc))
        elapsed = (time.perf_counter() - started) * 1000
        html = resp.text or ""
        tree = parse(html)
        return Page(
            url=url,
            final_url=str(resp.url),
            status=resp.status_code,
            headers={k.lower(): v for k, v in resp.headers.items()},
            html=html,
            elapsed_ms=elapsed,
            redirects=[str(item.url) for item in resp.history],
            http_version=resp.http_version or "",
            title=text_of(tree.css_first("title")),
        )


async def _fetch_assets(
    client: httpx.AsyncClient, urls: list[str], concurrency: int
) -> tuple[int, int]:
    sem = asyncio.Semaphore(concurrency)

    async def head(url: str) -> int:
        async with sem:
            try:
                resp = await client.head(url, timeout=5.0, follow_redirects=True)
            except httpx.HTTPError:
                return -1
            if resp.status_code >= 400:
                return -1
            try:
                return int(resp.headers.get("content-length") or 0)
            except ValueError:
                return 0

    sizes = await asyncio.gather(*(head(url) for url in urls))
    valid = [size for size in sizes if size >= 0]
    return len(valid), sum(valid)


def _build_client(
    *, timeout: float, headers: dict[str, str], limits: httpx.Limits
) -> httpx.AsyncClient:
    """Create the async client, tolerating malformed proxy env vars.

    Some environments (common with local proxy tools) set NO_PROXY entries like
    ``[::1]`` that httpx's environment parser cannot handle. Auditing our own
    sites should never die because of that, so fall back to ignoring env proxies.
    """
    kwargs = {
        "http2": True,
        "follow_redirects": True,
        "timeout": timeout,
        "headers": headers,
        "limits": limits,
    }
    try:
        return httpx.AsyncClient(**kwargs)
    except (httpx.InvalidURL, ValueError):
        return httpx.AsyncClient(trust_env=False, **kwargs)


async def crawl(
    url: str,
    *,
    timeout: float = 10.0,
    max_pages: int = 20,
    check_assets: bool = True,
    concurrency: int = 8,
) -> SiteData:
    url = normalize_url(url)
    headers = {
        "User-Agent": DEFAULT_UA,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    limits = httpx.Limits(max_connections=concurrency, max_keepalive_connections=concurrency)

    async with _build_client(timeout=timeout, headers=headers, limits=limits) as client:
        started = time.perf_counter()
        try:
            resp = await client.get(url)
        except httpx.HTTPError as exc:
            return SiteData(main=Page(url=url, error=_error_text(exc)))

        elapsed = (time.perf_counter() - started) * 1000
        html = resp.text or ""
        final_url = str(resp.url)
        tree = parse(html)
        main = Page(
            url=url,
            final_url=final_url,
            status=resp.status_code,
            headers={k.lower(): v for k, v in resp.headers.items()},
            html=html,
            elapsed_ms=elapsed,
            redirects=[str(item.url) for item in resp.history],
            http_version=resp.http_version or "",
            title=text_of(tree.css_first("title")),
        )

        if final_url.startswith("https://"):
            main.cert_days_left = await asyncio.to_thread(_cert_days_left, final_url)

        robots_txt, sitemap_status = await _fetch_meta(client, _origin(final_url))

        pages = [main]
        if max_pages > 1 and html:
            links = _collect_links(tree, final_url)[: max_pages - 1]
            sem = asyncio.Semaphore(concurrency)
            pages.extend(await asyncio.gather(*(_fetch_page(client, link, sem) for link in links)))

        asset_count = 0
        asset_bytes = 0
        if check_assets and html:
            asset_count, asset_bytes = await _fetch_assets(
                client, _collect_assets(tree, final_url), concurrency
            )

        return SiteData(
            main=main,
            pages=pages,
            robots_txt=robots_txt,
            sitemap_status=sitemap_status,
            total_asset_bytes=asset_bytes,
            asset_count=asset_count,
            is_chinese=is_chinese_page(tree),
        )