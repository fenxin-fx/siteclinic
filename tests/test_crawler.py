from siteclinic.checks.base import parse
from siteclinic.core import run_audit
from siteclinic.crawler import _collect_links, normalize_url


def test_normalize_url_adds_scheme():
    assert normalize_url("example.com") == "https://example.com"
    assert normalize_url("http://example.com") == "http://example.com"


def test_collect_links_stays_on_origin():
    tree = parse(
        """<body>
        <a href="/about">About</a>
        <a href="https://other.example.com/x">External</a>
        <a href="/brochure.pdf">PDF</a>
        <a href="#top">Anchor</a>
        <a href="/about#team">Duplicate</a>
        </body>"""
    )
    links = _collect_links(tree, "https://example.com/")
    assert links == ["https://example.com/about"]


async def test_crawl_local_site(live_server):
    audit = await run_audit(
        live_server + "/", max_pages=10, timeout=5, check_assets=True
    )
    site = audit.site
    assert site.main.status == 200
    assert site.main.title == "Demo"
    assert site.robots_txt is not None and "User-agent" in site.robots_txt
    assert site.sitemap_status == 200
    assert site.is_chinese is False
    urls = {page.url for page in site.pages}
    assert live_server + "/about" in urls
    assert any(page.status == 404 for page in site.pages)

    results = {r.id: r for r in audit.results}
    assert not results["broken_links"].passed
    assert results["http2"].applicable is False  # served over plain HTTP


async def test_crawl_handles_unreachable_host():
    import pytest

    from siteclinic.core import SiteError

    with pytest.raises(SiteError):
        await run_audit("http://127.0.0.1:1", timeout=1, max_pages=1)