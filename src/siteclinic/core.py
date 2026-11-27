"""Audit orchestration shared by the CLI and tests."""

from __future__ import annotations

from dataclasses import dataclass

from .checks import run_all
from .crawler import crawl
from .models import CheckResult, Scores, SiteData
from .score import compute_scores


class SiteError(RuntimeError):
    pass


@dataclass
class Audit:
    site: SiteData
    results: list[CheckResult]
    scores: Scores


async def run_audit(
    url: str,
    *,
    max_pages: int = 20,
    timeout: float = 10.0,
    check_assets: bool = True,
) -> Audit:
    site = await crawl(url, max_pages=max_pages, timeout=timeout, check_assets=check_assets)
    if site.main.error:
        raise SiteError(site.main.error)
    results = run_all(site.main, site)
    scores = compute_scores(results)
    return Audit(site=site, results=results, scores=scores)