from siteclinic.checks import run_all
from siteclinic.pricing import build_quote
from siteclinic.report import localize_evidence, render_report
from siteclinic.score import compute_scores

from .conftest import bad_site, good_site


def _render(site, lang="zh", brand="某某工作室", rate=300):
    results = run_all(site.main, site)
    scores = compute_scores(results)
    quote = build_quote(results, rate)
    return render_report(
        site=site,
        results=results,
        scores=scores,
        quote=quote,
        rate=rate,
        lang=lang,
        brand=brand,
    )


def test_report_is_self_contained_html():
    html = _render(good_site())
    assert html.startswith("<!doctype html>")
    assert "@page" in html
    assert "http://" not in html.split("<style>")[0].lower()  # no external assets in the head
    assert "<link" not in html
    assert "{{" not in html


def test_chinese_report_contains_brand_issues_and_quote():
    html = _render(bad_site(), brand="某某工作室", rate=300)
    assert "某某工作室" in html
    assert "网站未启用 HTTPS" in html
    assert "立即修复" in html
    assert "修复报价" in html
    assert "¥" in html
    assert "本报告基于" in html
    assert "费率 ¥300/小时" in html
    assert "按 P0–P2 优先级估算" in html
    assert "金额" in html
    assert "（缺失）" in html


def test_generic_evidence_is_localized_for_chinese():
    assert localize_evidence("(missing)", "zh") == "（缺失）"
    assert localize_evidence("2 synchronous scripts in <head>", "zh") == "2 个同步脚本位于 <head>"
    assert localize_evidence("14 assets, 3.4 MB", "zh") == "14 个资源，3.4 MB"
    assert localize_evidence("4/4 images without loading=lazy", "zh") == (
        '4/4 张图片未使用 loading="lazy"'
    )
    assert localize_evidence("(missing)", "en") == "(missing)"
    assert localize_evidence("https://example.com/a.png", "zh") == "https://example.com/a.png"


def test_english_report_localizes_chrome():
    html = _render(bad_site(), lang="en", brand="Studio X")
    assert "Studio X" in html
    assert "HTTPS is not enabled" in html
    assert "Fix now" in html
    assert "Repair estimate" in html
    assert "$" in html


def test_good_report_has_no_issue_cards():
    html = _render(good_site())
    assert "未发现明显问题" in html
    assert "暂无需报价的修复项" in html
    assert ">100<" in html or "100.0" in html


def test_report_shows_scope_and_pages():
    html = _render(good_site(), lang="en")
    assert "Scope: 2 pages" in html
    assert "Pages" not in html or "pages" in html