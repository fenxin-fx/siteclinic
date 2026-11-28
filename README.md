# SiteClinic

**A website audit CLI that produces a client-ready report and a repair quote — not another dashboard.**

You sell website fixes. SiteClinic turns a URL into a single-file HTML report you can send to a client today: scores, prioritized issues, evidence, suggested fixes, estimated hours, and a quote based on your hourly rate.

[中文说明](README.zh-CN.md) · [Live demo](https://fenxin-fx.github.io/siteclinic/sample-report.html) · [PDF](docs/sample-report.pdf)

![SiteClinic sample report](docs/preview.png)

```bash
$ siteclinic client-site.com --brand "North Studio" --rate 400

SiteClinic Auditing https://client-site.com …
┌──────────────────────────────────────────────┬──────────┬───────┐
│ Homepage is not loading                      │    P0    │  1 h  │
│ HTTPS is not enabled                         │    P0    │  4 h  │
│ Missing mobile viewport                      │    P1    │ 0.5 h │
└──────────────────────────────────────────────┴──────────┴───────┘

Overall score 46.7 / 100
Est. 12.5 h · repair quote $5,000
Report written to: /work/siteclinic-report.html
```

The report is self-contained: inline CSS, embedded logo, no fonts or scripts fetched. Open it offline, or print to PDF from any browser.

## Why this exists

Lighthouse and SEO crawlers are built for engineers. Freelancers and small studios need something else: a document that explains, in the client's language, what is broken, what it costs to fix, and why it matters. SiteClinic focuses on that last mile:

- **Quote, not just findings.** Every failed check carries an estimated repair time, grouped P0/P1/P2 and priced at your rate.
- **White-label.** `--brand` and `--logo` make the report yours.
- **China-ready checks.** ICP filing number, Baidu mobile meta, WeChat/social preview tags, and Chinese punctuation — checks international tools skip.
- **Bilingual.** `--locale zh` or `--locale en`.
- **No account, no server, no API key.** The audit runs locally; the report works offline.

## Install

Requires Python 3.10+.

```bash
git clone https://github.com/fenxin-fx/siteclinic.git
cd siteclinic
uv sync
uv run siteclinic https://example.com
```

or with pip:

```bash
pip install .
siteclinic https://example.com
```

## Usage

```bash
siteclinic <url> [options]

  -o, --out PATH        HTML report path (default: siteclinic-report.html)
      --brand TEXT      White-label brand (default: SiteClinic)
      --logo PATH       Logo embedded into the report (PNG/JPG/SVG)
      --rate FLOAT      Hourly rate used for the quote (default: 300)
      --locale [zh|en]  Report language (default: zh)
      --max-pages INT   Same-origin pages to check (default: 20)
      --timeout FLOAT   Per-request timeout in seconds (default: 10)
      --json PATH       Also write a machine-readable JSON result
      --fast            Skip asset size probing
```

Examples:

```bash
# Chinese report for a client, white-labeled, ¥500/hour
siteclinic example.cn --brand "山间设计工作室" --logo logo.png --rate 500

# English report plus JSON for CI or further processing
siteclinic example.com --locale en --json audit.json
```

## What gets checked

| Category | Examples |
|---|---|
| Availability & performance | HTTP status, TTFB, redirects, gzip/brotli, HTTP/2, viewport, render-blocking scripts, lazy loading, page weight, broken internal links |
| Security & HTTPS | HTTPS, certificate expiry, mixed content, HSTS, CSP, X-Frame-Options, nosniff, Referrer-Policy, Permissions-Policy |
| Search optimization | title and description length (CJK-aware width), H1, canonical, noindex, Open Graph, `lang`, sitemap, robots.txt, JSON-LD, duplicate titles |
| Content & accessibility | image alt text, form labels, button text, empty links, heading hierarchy |
| China readiness | ICP filing number, Baidu mobile meta, Chinese punctuation consistency |

Checks that do not apply are excluded from scoring rather than counted as failures. China-specific checks only run when the page is detected as Chinese.

## Scoring and quote methodology

Each category is scored 0–100 as the weighted pass ratio of its applicable checks. The overall score is a weighted average:

| Category | Weight |
|---|---|
| Availability & performance | 25% |
| Security & HTTPS | 25% |
| Search optimization | 20% |
| Content & accessibility | 15% |
| China readiness | 15% |

The quote is the sum of estimated repair hours for failed checks, multiplied by `--rate`. Hours are deliberately conservative and are meant as a starting point for your own estimate.

## Limitations

- No JavaScript execution: SPAs and client-rendered content are evaluated on their initial HTML.
- Performance figures are approximations (TTFB, compression, asset sizes via `HEAD`), not lab measurements.
- At most 20 same-origin pages are checked by default; this is a first-pass audit, not a full crawl.
- The report is a sales and communication tool, not a security assessment or compliance certificate.
- Asset sizes depend on servers returning `Content-Length`; otherwise that check is limited.

## Privacy

SiteClinic talks only to the target site and the resources it references. There is no telemetry, account, or hosted service. Reports are written to your local disk.

## Development

```bash
uv sync --extra dev
uv run pytest
uv run ruff check .
```

Tests are fully offline: synthetic pages plus a local HTTP server fixture.

## License

MIT