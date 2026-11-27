"""HTTPS and security header checks."""

from __future__ import annotations

from urllib.parse import urljoin

from ..models import Page, SiteData
from ..registry import make
from .base import header, parse


def run(page: Page, data: SiteData) -> list:
    tree = parse(page.html)
    results = []
    is_https = page.scheme == "https"

    results.append(
        make(
            "https_enabled",
            passed=is_https,
            evidence=page.final_url or page.url,
            applicable=not page.error,
        )
    )

    if is_https and page.cert_days_left is not None:
        results.append(
            make(
                "cert_expiry",
                passed=page.cert_days_left >= 30,
                evidence=f"certificate expires in {page.cert_days_left} days",
                days=page.cert_days_left,
            )
        )
    else:
        results.append(make("cert_expiry", passed=True, applicable=False))

    mixed = []
    for selector, attr in (
        ("img", "src"),
        ("script", "src"),
        ("link", "href"),
        ("iframe", "src"),
        ("source", "src"),
        ("video", "src"),
        ("audio", "src"),
    ):
        for node in tree.css(selector):
            value = (node.attributes.get(attr) or "").strip()
            if value.lower().startswith("http://"):
                mixed.append(urljoin(page.final_url or page.url, value))
    results.append(
        make(
            "mixed_content",
            passed=not mixed,
            evidence="\n".join(mixed[:5]),
            applicable=is_https,
            count=len(mixed),
        )
    )

    results.append(
        make(
            "hsts",
            passed=bool(header(page, "strict-transport-security")),
            evidence=header(page, "strict-transport-security") or "(missing)",
            applicable=is_https,
        )
    )

    results.append(
        make(
            "csp",
            passed=bool(header(page, "content-security-policy")),
            evidence=header(page, "content-security-policy")[:200] or "(missing)",
            applicable=bool(page.html),
        )
    )

    required = {
        "x-frame-options": lambda v: bool(v),
        "x-content-type-options": lambda v: "nosniff" in v.lower(),
        "referrer-policy": lambda v: bool(v),
        "permissions-policy": lambda v: bool(v),
    }
    missing = [name for name, valid in required.items() if not valid(header(page, name))]
    results.append(
        make(
            "security_headers",
            passed=not missing,
            evidence=", ".join(missing) or "(all present)",
            applicable=bool(page.html),
            missing=", ".join(missing),
        )
    )

    return results