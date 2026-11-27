"""Render docs/sample-report.html from a synthetic demo site (no network)."""

from __future__ import annotations

from pathlib import Path

from siteclinic.checks import run_all
from siteclinic.models import Page, SiteData
from siteclinic.pricing import build_quote
from siteclinic.report import render_report
from siteclinic.score import compute_scores

ROOT = Path(__file__).resolve().parents[1]

HTML = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>云杉民宿 · 莫干山山景小院</title>
  <link rel="canonical" href="https://yunshan-demo.cn/">
  <meta name="applicable-device" content="pc,mobile">
  <meta name="description" content="莫干山山景民宿。">
  <script type="application/ld+json">{"@context": "https://schema.org", "@type": "LodgingBusiness"}</script>
  <script src="/main.js"></script>
  <script src="/analytics.js"></script>
</head>
<body>
  <h1>云杉民宿</h1>
  <h3>山景房</h3>
  <p>云杉民宿位于莫干山半山腰,共有十二间客房.每间都能看到竹林,欢迎预订。</p>
  <img src="/room-1.jpg">
  <img src="/room-2.jpg">
  <img src="/room-3.jpg">
  <img src="/room-4.jpg">
  <div class="booking">
    <input name="date" placeholder="入住日期">
    <button>立即预订</button>
  </div>
  <footer>
    <a href="#">微信</a>
    <a href="/about"></a>
    浙ICP备2026123456号-1
  </footer>
</body>
</html>
"""


def build_demo() -> SiteData:
    main = Page(
        url="https://yunshan-demo.cn/",
        final_url="https://yunshan-demo.cn/",
        status=200,
        headers={
            "content-type": "text/html; charset=utf-8",
            "content-encoding": "gzip",
            "x-frame-options": "SAMEORIGIN",
        },
        html=HTML,
        elapsed_ms=640.0,
        redirects=[],
        http_version="HTTP/2",
        cert_days_left=18,
        title="云杉民宿 · 莫干山山景小院",
    )
    about = Page(
        url="https://yunshan-demo.cn/about",
        final_url="https://yunshan-demo.cn/about",
        status=200,
        html="<html lang='zh-CN'><head><title>关于云杉民宿</title></head><body><h1>关于</h1></body></html>",
        title="关于云杉民宿",
    )
    return SiteData(
        main=main,
        pages=[main, about],
        robots_txt=None,
        sitemap_status=404,
        total_asset_bytes=int(3.4 * 1024 * 1024),
        asset_count=14,
        is_chinese=True,
    )


def main() -> None:
    site = build_demo()
    results = run_all(site.main, site)
    scores = compute_scores(results)
    quote = build_quote(results, rate=400)
    html = render_report(
        site=site,
        results=results,
        scores=scores,
        quote=quote,
        rate=400,
        lang="zh",
        brand="山间设计工作室",
    )
    target = ROOT / "docs" / "sample-report.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")
    print(f"wrote {target}")
    print(f"score={scores.overall} issues={sum(1 for r in results if r.applicable and not r.passed)}")
    print(f"quote={quote.amount}")


if __name__ == "__main__":
    main()