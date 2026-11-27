"""Shared data structures for crawling, checks, scoring, and reporting."""

from __future__ import annotations

from dataclasses import dataclass, field

CATEGORIES: list[tuple[str, float]] = [
    ("availability", 0.25),
    ("security", 0.25),
    ("seo", 0.20),
    ("content", 0.15),
    ("cn", 0.15),
]

CATEGORY_KEYS = [key for key, _ in CATEGORIES]
CATEGORY_WEIGHTS = dict(CATEGORIES)


@dataclass
class Page:
    url: str
    final_url: str = ""
    status: int = 0
    headers: dict[str, str] = field(default_factory=dict)
    html: str = ""
    elapsed_ms: float = 0.0
    redirects: list[str] = field(default_factory=list)
    http_version: str = "HTTP/1.1"
    cert_days_left: int | None = None
    error: str | None = None
    title: str = ""

    @property
    def scheme(self) -> str:
        return "https" if self.final_url.lower().startswith("https://") else "http"


@dataclass
class SiteData:
    main: Page
    pages: list[Page] = field(default_factory=list)
    robots_txt: str | None = None
    sitemap_status: int | None = None
    total_asset_bytes: int = 0
    asset_count: int = 0
    is_chinese: bool = False


@dataclass
class CheckResult:
    id: str
    category: str
    severity: str
    weight: float
    effort: float
    passed: bool
    applicable: bool = True
    evidence: str = ""
    params: dict = field(default_factory=dict)
    msg_key: str | None = None

    @property
    def message_id(self) -> str:
        return self.msg_key or self.id


@dataclass
class CategoryScore:
    key: str
    score: float | None
    passed: int
    total: int


@dataclass
class Scores:
    categories: list[CategoryScore]
    overall: float | None


@dataclass
class QuoteLine:
    severity: str
    count: int
    hours: float
    amount: float


@dataclass
class Quote:
    lines: list[QuoteLine]
    hours: float
    amount: float