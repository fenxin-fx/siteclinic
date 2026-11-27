from siteclinic.checks import run_all
from siteclinic.registry import SPECS

from .conftest import BAD_HTML, SECURE_HEADERS, bad_site, good_site, make_page


def test_every_registered_check_runs():
    results = run_all(good_site().main, good_site())
    assert {r.id for r in results} == set(SPECS)


def test_good_page_passes_everything():
    site = good_site()
    failed = [r.id for r in run_all(site.main, site) if r.applicable and not r.passed]
    assert failed == []


def test_bad_page_flags_expected_checks():
    site = bad_site()
    failed = {r.id for r in run_all(site.main, site) if r.applicable and not r.passed}
    expected = {
        "http_status",
        "response_time",
        "redirects",
        "compression",
        "viewport",
        "render_blocking",
        "lazy_loading",
        "page_weight",
        "broken_links",
        "https_enabled",
        "csp",
        "security_headers",
        "title",
        "h1",
        "robots_meta",
        "og_tags",
        "html_lang",
        "sitemap",
        "robots_txt",
        "jsonld",
        "duplicate_titles",
        "img_alt",
        "form_labels",
        "button_text",
        "empty_links",
        "heading_hierarchy",
        "icp_record",
        "baidu_mobile",
        "cjk_punctuation",
    }
    assert expected <= failed


def test_http_site_skips_tls_only_checks():
    site = bad_site()
    results = {r.id: r for r in run_all(site.main, site)}
    assert not results["hsts"].applicable
    assert not results["cert_expiry"].applicable
    assert not results["mixed_content"].applicable


def test_mixed_content_detected_on_https_page():
    html = """<html lang="en"><head><title>Mixed content demo site</title></head>
    <body><h1>Hello</h1><img src="http://cdn.example.com/a.png" alt="a"></body></html>"""
    page = make_page(html=html, headers=SECURE_HEADERS)
    site = good_site()
    site.main = page
    site.pages = [page]
    results = {r.id: r for r in run_all(page, site)}
    assert not results["mixed_content"].passed
    assert "http://cdn.example.com/a.png" in results["mixed_content"].evidence


def test_foreign_site_skips_china_checks():
    page = make_page(
        html="<html lang='en'><head><title>English demo website for testing</title></head>"
        "<body><h1>Hello</h1><p>Plain English content only.</p></body></html>"
    )
    site = good_site()
    site.main = page
    site.pages = [page]
    site.is_chinese = False
    results = run_all(page, site)
    for check_id in ("icp_record", "baidu_mobile", "cjk_punctuation"):
        result = next(r for r in results if r.id == check_id)
        assert not result.applicable


def test_noindex_is_reported_as_p0():
    html = """<html lang="en"><head><title>Noindex demo page for test</title>
    <meta name="robots" content="noindex"></head><body><h1>Hi</h1></body></html>"""
    page = make_page(html=html)
    site = good_site()
    site.main = page
    site.pages = [page]
    result = next(r for r in run_all(page, site) if r.id == "robots_meta")
    assert not result.passed
    assert result.severity == "P0"


def test_bad_page_html_is_parsed_without_crash():
    site = bad_site()
    results = run_all(site.main, site)
    assert len(results) == len(SPECS)
    assert BAD_HTML.splitlines()[0] in site.main.html