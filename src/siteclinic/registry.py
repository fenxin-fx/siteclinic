"""Check registry: static metadata for every audit check."""

from __future__ import annotations

from dataclasses import dataclass

from .models import CheckResult


@dataclass(frozen=True)
class CheckSpec:
    id: str
    category: str
    severity: str  # P0 / P1 / P2
    weight: float
    effort: float  # estimated repair hours


def _spec(category: str, severity: str, weight: float, effort: float):
    def build(cid: str) -> CheckSpec:
        return CheckSpec(cid, category, severity, weight, effort)

    return build


_av = _spec("availability", "P0", 2.0, 1.0)

SPECS: dict[str, CheckSpec] = {
    # Availability & performance
    "http_status": _av("http_status"),
    "response_time": _spec("availability", "P1", 1.0, 2.0)("response_time"),
    "redirects": _spec("availability", "P2", 0.5, 0.5)("redirects"),
    "compression": _spec("availability", "P1", 0.8, 0.5)("compression"),
    "http2": _spec("availability", "P2", 0.5, 1.0)("http2"),
    "viewport": _spec("availability", "P1", 1.0, 0.5)("viewport"),
    "render_blocking": _spec("availability", "P1", 0.8, 1.5)("render_blocking"),
    "lazy_loading": _spec("availability", "P2", 0.5, 1.0)("lazy_loading"),
    "page_weight": _spec("availability", "P1", 0.8, 3.0)("page_weight"),
    "broken_links": _spec("availability", "P0", 1.5, 2.0)("broken_links"),
    # Security
    "https_enabled": _spec("security", "P0", 2.0, 4.0)("https_enabled"),
    "cert_expiry": _spec("security", "P1", 1.0, 1.0)("cert_expiry"),
    "mixed_content": _spec("security", "P0", 1.5, 2.0)("mixed_content"),
    "hsts": _spec("security", "P1", 0.6, 0.5)("hsts"),
    "csp": _spec("security", "P1", 0.8, 1.5)("csp"),
    "security_headers": _spec("security", "P2", 0.6, 1.0)("security_headers"),
    # SEO
    "title": _spec("seo", "P0", 1.2, 0.5)("title"),
    "title_length": _spec("seo", "P2", 0.4, 0.3)("title_length"),
    "meta_description": _spec("seo", "P1", 0.8, 0.5)("meta_description"),
    "meta_description_length": _spec("seo", "P2", 0.3, 0.3)("meta_description_length"),
    "h1": _spec("seo", "P1", 0.8, 0.5)("h1"),
    "canonical": _spec("seo", "P2", 0.4, 0.3)("canonical"),
    "robots_meta": _spec("seo", "P0", 1.2, 0.2)("robots_meta"),
    "og_tags": _spec("seo", "P2", 0.6, 0.5)("og_tags"),
    "html_lang": _spec("seo", "P2", 0.3, 0.2)("html_lang"),
    "sitemap": _spec("seo", "P2", 0.5, 0.5)("sitemap"),
    "robots_txt": _spec("seo", "P2", 0.3, 0.2)("robots_txt"),
    "jsonld": _spec("seo", "P2", 0.4, 0.5)("jsonld"),
    "duplicate_titles": _spec("seo", "P2", 0.5, 1.0)("duplicate_titles"),
    # Content & accessibility
    "img_alt": _spec("content", "P1", 1.0, 2.0)("img_alt"),
    "form_labels": _spec("content", "P1", 0.8, 1.0)("form_labels"),
    "button_text": _spec("content", "P2", 0.4, 0.5)("button_text"),
    "empty_links": _spec("content", "P2", 0.4, 0.5)("empty_links"),
    "heading_hierarchy": _spec("content", "P2", 0.4, 1.0)("heading_hierarchy"),
    # China-specific
    "icp_record": _spec("cn", "P1", 1.0, 0.5)("icp_record"),
    "baidu_mobile": _spec("cn", "P2", 0.4, 0.5)("baidu_mobile"),
    "cjk_punctuation": _spec("cn", "P2", 0.3, 0.5)("cjk_punctuation"),
}


def make(
    check_id: str,
    passed: bool,
    evidence: str = "",
    applicable: bool = True,
    msg_key: str | None = None,
    **params,
) -> CheckResult:
    spec = SPECS[check_id]
    return CheckResult(
        id=check_id,
        category=spec.category,
        severity=spec.severity,
        weight=spec.weight,
        effort=spec.effort,
        passed=passed,
        applicable=applicable,
        evidence=evidence,
        params=params,
        msg_key=msg_key,
    )