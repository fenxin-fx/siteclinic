"""Run every check module and collect the results."""

from __future__ import annotations

import logging

from ..models import CheckResult, Page, SiteData
from . import availability, cn, content, security, seo

log = logging.getLogger(__name__)

MODULES = (availability, security, seo, content, cn)


def run_all(page: Page, data: SiteData) -> list[CheckResult]:
    results: list[CheckResult] = []
    for module in MODULES:
        try:
            results.extend(module.run(page, data))
        except Exception:  # pragma: no cover - defensive: one broken check must not kill the audit
            log.exception("check module %s failed", module.__name__)
    return results