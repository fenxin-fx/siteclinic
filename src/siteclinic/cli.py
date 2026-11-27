"""Command-line entry point."""

from __future__ import annotations

import asyncio
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from . import __version__
from .core import SiteError, run_audit
from .i18n import ui
from .pricing import build_quote
from .report import localize_issue, render_report

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    rich_markup_mode="rich",
    help="Audit a website and generate a client-ready HTML report with a repair quote.",
)
console = Console()

SEVERITY_ORDER = {"P0": 0, "P1": 1, "P2": 2}


@app.command()
def audit(
    url: str = typer.Argument(..., metavar="URL", help="Site URL, e.g. https://example.com"),
    out: Path = typer.Option(
        Path("siteclinic-report.html"), "--out", "-o", help="Path of the HTML report."
    ),
    brand: str = typer.Option(
        "SiteClinic", "--brand", help="White-label brand shown in the report."
    ),
    logo: Path | None = typer.Option(
        None, "--logo", help="Logo image (PNG/JPG/SVG) embedded into the report."
    ),
    rate: float = typer.Option(300.0, "--rate", min=0, help="Hourly rate used for the quote."),
    locale: str = typer.Option("zh", "--locale", help="Report language: zh or en."),
    max_pages: int = typer.Option(20, "--max-pages", min=1, max=100, help="Pages to check."),
    timeout: float = typer.Option(10.0, "--timeout", min=1, max=60, help="Request timeout in seconds."),
    json_out: Path | None = typer.Option(
        None, "--json", help="Also write a machine-readable JSON result."
    ),
    fast: bool = typer.Option(False, "--fast", help="Skip asset size probing."),
) -> None:
    """Run a website audit and write an HTML report."""
    lang = (locale or "zh").lower()
    if lang not in ("zh", "en"):
        raise typer.BadParameter("locale must be zh or en", param_hint="--locale")

    console.print(f"[bold blue]SiteClinic[/] {ui(lang, 'cli_intro', url=url)}")
    try:
        audit_result = asyncio.run(
            run_audit(
                url,
                max_pages=max_pages,
                timeout=timeout,
                check_assets=not fast,
            )
        )
    except (SiteError, ValueError) as exc:
        console.print(f"[red]{ui(lang, 'cli_error', error=exc)}[/]")
        raise typer.Exit(code=2) from exc

    quote = build_quote(audit_result.results, rate)

    try:
        html = render_report(
            site=audit_result.site,
            results=audit_result.results,
            scores=audit_result.scores,
            quote=quote,
            rate=rate,
            lang=lang,
            brand=brand,
            logo_path=logo,
        )
    except FileNotFoundError as exc:
        console.print(f"[red]{ui(lang, 'cli_logo_error', path=exc.filename or logo)}[/]")
        raise typer.Exit(code=2) from exc

    out = out.expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")

    failed = [r for r in audit_result.results if r.applicable and not r.passed]
    failed.sort(key=lambda r: (SEVERITY_ORDER[r.severity], -r.weight))
    if failed:
        table = Table(show_header=True, header_style="bold", box=None, pad_edge=False)
        table.add_column(ui(lang, "issues"), overflow="fold")
        table.add_column("P0/P1/P2", justify="center", no_wrap=True)
        table.add_column(ui(lang, "hours"), justify="right", no_wrap=True)
        for result in failed[:10]:
            issue = localize_issue(result, lang)
            table.add_row(issue["title"], result.severity, issue["hours"])
        console.print(table)
        if len(failed) > 10:
            console.print(f"[dim]… {len(failed) - 10} more[/]")

    overall = audit_result.scores.overall
    console.print("")
    if overall is not None:
        console.print(f"[bold]{ui(lang, 'cli_score', score=f'{overall:.1f}')}[/]")
    console.print(
        ui(
            lang,
            "cli_quote",
            hours=f"{quote.hours:g}",
            currency="¥" if lang == "zh" else "$",
            amount=f"{quote.amount:,.0f}",
        )
    )
    console.print(f"[green]{ui(lang, 'cli_done')}:[/] [bold]{out.resolve()}[/]")

    if json_out:
        json_path = json_out.expanduser()
        json_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "tool": "siteclinic",
            "version": __version__,
            "url": audit_result.site.main.final_url or audit_result.site.main.url,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "locale": lang,
            "rate": rate,
            "pages_checked": len(audit_result.site.pages),
            "scores": {
                "overall": audit_result.scores.overall,
                "categories": {
                    category.key: category.score for category in audit_result.scores.categories
                },
            },
            "quote": {
                "currency": "¥" if lang == "zh" else "$",
                "hours": quote.hours,
                "amount": quote.amount,
                "lines": [asdict(line) for line in quote.lines],
            },
            "checks": [
                {
                    "id": result.id,
                    "category": result.category,
                    "severity": result.severity,
                    "passed": result.passed,
                    "applicable": result.applicable,
                    "weight": result.weight,
                    "effort_hours": result.effort,
                    "evidence": result.evidence,
                    **{
                        field: localize_issue(result, lang)[field]
                        for field in ("title", "detail", "fix")
                    },
                }
                for result in audit_result.results
            ],
        }
        json_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        console.print(f"[green]{ui(lang, 'cli_json_done')}:[/] [bold]{json_path.resolve()}[/]")


def main() -> None:
    app()


if __name__ == "__main__":
    main()