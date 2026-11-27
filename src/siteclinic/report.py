"""Render the client-facing single-file HTML report."""

from __future__ import annotations

import base64
import mimetypes
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from jinja2 import Environment, PackageLoader

from .i18n import category_label, finding_text, severity_label, ui
from .models import CATEGORY_KEYS, CheckResult, Quote, Scores, SiteData

env = Environment(
    loader=PackageLoader("siteclinic", "templates"),
    autoescape=True,
    trim_blocks=True,
    lstrip_blocks=True,
)

SEVERITY_ORDER = ("P0", "P1", "P2")
RING_RADIUS = 54
RING_CIRCUMFERENCE = round(2 * 3.141592653589793 * RING_RADIUS, 2)


def score_color(score: float | None) -> str:
    if score is None:
        return "#94A3B8"
    if score >= 85:
        return "#16A34A"
    if score >= 70:
        return "#2563EB"
    if score >= 50:
        return "#D97706"
    return "#DC2626"


_EVIDENCE_ZH = {
    "(missing)": "（缺失）",
    "(not found)": "（未找到）",
    "(not set)": "（未设置）",
    "(no viewport meta)": "（未设置 viewport meta）",
    "(no mobile meta)": "（未设置移动端 meta）",
    "(no JSON-LD)": "（无 JSON-LD）",
    "(clean)": "（未发现混用）",
    "(none)": "（无）",
    "(unknown)": "（未知）",
    "(all present)": "（已齐全）",
    "(complete)": "（已齐全）",
    "no inputs": "无表单输入",
    "no buttons": "无按钮",
    "no links": "无链接",
    "too few headings": "标题层级过少",
    "single page": "仅检测 1 个页面",
    "robots.txt found": "已找到 robots.txt",
    "robots.txt not found": "未找到 robots.txt",
    "viewport meta found": "已设置 viewport meta",
}

_EVIDENCE_ZH_PATTERNS = (
    (re.compile(r"^(\d+) synchronous scripts in <head>$"), r"\1 个同步脚本位于 <head>"),
    (re.compile(r"^(\d+)/(\d+) images without loading=lazy$"), r'\1/\2 张图片未使用 loading="lazy"'),
    (re.compile(r"^(\d+) assets, ([\d.]+) MB$"), r"\1 个资源，\2 MB"),
    (re.compile(r"^certificate expires in (\d+) days$"), r"证书剩余 \1 天"),
    (re.compile(r"^(\d+) blocks, (\d+) invalid$"), r"\1 段，\2 段不可解析"),
    (re.compile(r"^(\d+)/(\d+) buttons without text$"), r"\1/\2 个按钮缺少文本"),
    (re.compile(r"^width (\d+)$"), r"字宽 \1"),
    (re.compile(r"^(\d+) H1 elements, all empty$"), r"共 \1 个 H1，均无文本"),
)


def localize_evidence(evidence: str, lang: str) -> str:
    """Translate generic evidence phrases so Chinese reports read consistently.

    URLs, header values, and raw snippets are left untouched on purpose.
    """
    if lang != "zh" or not evidence:
        return evidence
    translated = []
    for line in evidence.splitlines():
        clean = line.strip()
        if clean in _EVIDENCE_ZH:
            line = line.replace(clean, _EVIDENCE_ZH[clean])
        else:
            for pattern, replacement in _EVIDENCE_ZH_PATTERNS:
                if pattern.match(clean):
                    line = pattern.sub(replacement, clean)
                    break
        translated.append(line)
    return "\n".join(translated)


def localize_issue(result: CheckResult, lang: str) -> dict:
    message_id = result.message_id
    return {
        "id": result.id,
        "category": result.category,
        "severity": result.severity,
        "severity_label": severity_label(lang, result.severity),
        "category_label": category_label(lang, result.category),
        "title": finding_text(lang, message_id, "title", **result.params),
        "detail": finding_text(lang, message_id, "detail", **result.params),
        "fix": finding_text(lang, message_id, "fix", **result.params),
        "evidence": localize_evidence(result.evidence, lang),
        "hours": f"{result.effort:g}",
    }


def logo_data_uri(path: Path | None) -> str | None:
    if path is None:
        return None
    raw = path.read_bytes()
    mime = mimetypes.guess_type(str(path))[0] or "image/png"
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def render_report(
    *,
    site: SiteData,
    results: list[CheckResult],
    scores: Scores,
    quote: Quote,
    rate: float,
    lang: str,
    brand: str,
    logo_path: Path | None = None,
) -> str:
    domain = urlparse(site.main.final_url or site.main.url).netloc or site.main.url
    today = date.today().isoformat()
    currency = "¥" if lang == "zh" else "$"
    rate_text = f"{rate:g}"

    failed = [r for r in results if r.applicable and not r.passed]
    failed.sort(
        key=lambda r: (
            SEVERITY_ORDER.index(r.severity),
            CATEGORY_KEYS.index(r.category),
            -r.weight,
        )
    )
    issues = [localize_issue(r, lang) for r in failed]

    groups = []
    for severity in SEVERITY_ORDER:
        items = [issue for issue in issues if issue["severity"] == severity]
        if items:
            groups.append(
                {
                    "severity": severity,
                    "label": severity_label(lang, severity),
                    "entries": items,
                }
            )

    counts = {severity: sum(1 for r in failed if r.severity == severity) for severity in SEVERITY_ORDER}
    pending = len(failed)
    passed = sum(1 for r in results if r.applicable and r.passed)
    applicable_total = pending + passed

    categories = []
    for category in scores.categories:
        categories.append(
            {
                "key": category.key,
                "label": category_label(lang, category.key),
                "score": category.score,
                "score_text": f"{category.score:.1f}" if category.score is not None else "—",
                "bar": category.score if category.score is not None else 0,
                "color": score_color(category.score),
                "passed": category.passed,
                "total": category.total,
            }
        )

    quote_lines = [
        {
            "severity": line.severity,
            "label": severity_label(lang, line.severity),
            "count": line.count,
            "hours": f"{line.hours:g}",
            "amount": f"{currency}{line.amount:,.0f}",
        }
        for line in quote.lines
    ]

    chrome = {
        "tagline": ui(lang, "tagline"),
        "score": ui(lang, "score"),
        "pending": ui(lang, "pending"),
        "hours": ui(lang, "hours"),
        "hours_unit": ui(lang, "hours_unit"),
        "hours_note": ui(lang, "hours_note"),
        "quote_short": ui(lang, "quote_short"),
        "rate_note": ui(lang, "rate_note", currency=currency, rate=rate_text),
        "categories": ui(lang, "categories"),
        "issues": ui(lang, "issues"),
        "evidence": ui(lang, "evidence"),
        "fix": ui(lang, "fix"),
        "quote_title": ui(lang, "quote_title"),
        "quote_total": ui(lang, "quote_total"),
        "quote_empty": ui(lang, "quote_empty"),
        "amount": ui(lang, "amount"),
        "no_issues": ui(lang, "no_issues"),
        "scope": ui(lang, "scope", pages=len(site.pages), date=today),
        "footer_generated": ui(lang, "footer_generated"),
        "disclaimer": ui(lang, "disclaimer"),
    }

    overall = scores.overall
    ring_offset = round(RING_CIRCUMFERENCE * (1 - (overall or 0) / 100), 2)

    template = env.get_template("report.html.j2")
    return template.render(
        lang="zh-CN" if lang == "zh" else "en",
        title=ui(lang, "report_title", domain=domain),
        domain=domain,
        brand=brand,
        logo=logo_data_uri(logo_path),
        date=today,
        chrome=chrome,
        overall=overall,
        overall_text=f"{overall:.1f}" if overall is not None else "—",
        score_color=score_color(overall),
        ring_radius=RING_RADIUS,
        ring_circumference=RING_CIRCUMFERENCE,
        ring_offset=ring_offset,
        counts=counts,
        pending=pending,
        passed=passed,
        applicable_total=applicable_total,
        categories=categories,
        groups=groups,
        issues_count=len(issues),
        passed_note=ui(lang, "passed_note", n=passed),
        quote={
            "lines": quote_lines,
            "hours": f"{quote.hours:g}",
            "amount": f"{currency}{quote.amount:,.0f}",
            "note": ui(lang, "quote_note", currency=currency, rate=rate_text),
        },
    )