"""Shared fixtures: synthetic pages, a local HTTP server, and helpers."""

from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from siteclinic.models import Page, SiteData

SECURE_HEADERS = {
    "content-encoding": "gzip",
    "strict-transport-security": "max-age=31536000; includeSubDomains",
    "content-security-policy": "default-src 'self'",
    "x-frame-options": "SAMEORIGIN",
    "x-content-type-options": "nosniff",
    "referrer-policy": "strict-origin-when-cross-origin",
    "permissions-policy": "geolocation=()",
}

GOOD_HTML = """<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="applicable-device" content="pc,mobile">
  <title>杭州企业网站建设与小程序开发 - 某某科技</title>
  <meta name="description" content="杭州企业网站建设与小程序开发服务，覆盖西湖、滨江与余杭，提供从策划到上线的一站式支持，欢迎预约免费诊断。">
  <link rel="canonical" href="https://example.com/">
  <meta property="og:title" content="杭州企业网站建设">
  <meta property="og:description" content="一站式建站服务">
  <meta property="og:image" content="https://example.com/cover.jpg">
  <meta property="og:url" content="https://example.com/">
  <script type="application/ld+json">{"@context":"https://schema.org","@type":"LocalBusiness","name":"某某科技"}</script>
</head>
<body>
  <h1>杭州企业网站建设</h1>
  <h2>我们的服务</h2>
  <p>我们提供网站建设、小程序开发与长期维护，交付清晰、进度透明。</p>
  <img src="/team.jpg" alt="团队合影">
  <img src="/office.jpg" alt="">
  <form>
    <label for="name">姓名</label>
    <input id="name" name="name" type="text">
    <button type="submit">提交咨询</button>
  </form>
  <a href="/about">关于我们</a>
  <a href="/contact">联系方式</a>
  <footer>浙ICP备12345678号-1</footer>
</body>
</html>
"""

BAD_HTML = """<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="robots" content="noindex">
  <script src="/a.js"></script>
  <script src="/b.js"></script>
  <script src="/c.js"></script>
  <script type="application/ld+json">{not valid json}</script>
</head>
<body>
  <h2>服务介绍</h2>
  <h4>流程</h4>
  <p>你好,世界。我们提供网站建设.价格透明,欢迎咨询。</p>
  <img src="/one.jpg">
  <img src="/two.jpg">
  <img src="/three.jpg">
  <img src="/four.jpg">
  <img src="/five.jpg">
  <img src="/six.jpg">
  <input name="phone">
  <button></button>
  <a href="/empty"></a>
  <a href="/missing">失效页面</a>
  <h2>另一段</h2>
  <h4>又跳级</h4>
</body>
</html>
"""


def make_page(
    *,
    html: str,
    url: str = "https://example.com/",
    status: int = 200,
    headers: dict | None = None,
    elapsed_ms: float = 120.0,
    redirects: list[str] | None = None,
    http_version: str = "HTTP/2",
    cert_days_left: int | None = 90,
    title: str = "",
) -> Page:
    return Page(
        url=url,
        final_url=url,
        status=status,
        headers={
            k.lower(): v
            for k, v in (SECURE_HEADERS if headers is None else headers).items()
        },
        html=html,
        elapsed_ms=elapsed_ms,
        redirects=redirects or [],
        http_version=http_version,
        cert_days_left=cert_days_left,
        title=title,
    )


def good_site() -> SiteData:
    main = make_page(html=GOOD_HTML, title="杭州企业网站建设与小程序开发 - 某某科技")
    about = make_page(
        html="<html lang='zh-CN'><head><title>关于我们 - 某某科技</title></head><body></body></html>",
        url="https://example.com/about",
        title="关于我们 - 某某科技",
    )
    return SiteData(
        main=main,
        pages=[main, about],
        robots_txt="User-agent: *\nAllow: /\nSitemap: https://example.com/sitemap.xml",
        sitemap_status=200,
        total_asset_bytes=0,
        asset_count=0,
        is_chinese=True,
    )


def bad_site() -> SiteData:
    main = make_page(
        html=BAD_HTML,
        url="http://example.com/",
        status=500,
        headers={},
        elapsed_ms=2600.0,
        redirects=["http://example.com/a", "http://example.com/b"],
        http_version="HTTP/1.1",
        cert_days_left=None,
        title="",
    )
    broken = make_page(
        html="<html><head><title>Home</title></head><body></body></html>",
        url="http://example.com/missing",
        status=404,
        title="Home",
    )
    duplicate = make_page(
        html="<html><head><title>Home</title></head><body></body></html>",
        url="http://example.com/dupe",
        status=200,
        title="Home",
    )
    return SiteData(
        main=main,
        pages=[main, broken, duplicate],
        robots_txt=None,
        sitemap_status=404,
        total_asset_bytes=6 * 1024 * 1024,
        asset_count=9,
        is_chinese=True,
    )


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # silence test server
        pass

    def _send(self, code: int, body: bytes, ctype: str = "text/html; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_HEAD(self):
        if self.path == "/a.png":
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", "2048")
            self.end_headers()
            return
        self.send_response(404)
        self.end_headers()

    def do_GET(self):
        routes = {
            "/": (
                200,
                """<!doctype html><html lang="en"><head><title>Demo</title></head>
                <body><h1>Demo</h1><img src="/a.png" alt="x">
                <a href="/about">About</a><a href="/missing">Missing</a></body></html>""",
                "text/html; charset=utf-8",
            ),
            "/about": (
                200,
                "<!doctype html><html lang='en'><head><title>About us</title></head><body><h1>About</h1></body></html>",
                "text/html; charset=utf-8",
            ),
            "/missing": (404, "<h1>Not found</h1>", "text/html; charset=utf-8"),
            "/robots.txt": (200, "User-agent: *\nAllow: /", "text/plain"),
            "/sitemap.xml": (200, "<urlset></urlset>", "application/xml"),
        }
        code, body, ctype = routes.get(self.path, (404, "nope", "text/plain"))
        self._send(code, body.encode("utf-8"), ctype)


@pytest.fixture(scope="module")
def live_server():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    thread.join(timeout=5)