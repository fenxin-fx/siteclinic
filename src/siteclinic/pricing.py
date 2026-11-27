"""Turn failed checks into a repair quote."""

from __future__ import annotations

from .models import CheckResult, Quote, QuoteLine


def build_quote(results: list[CheckResult], rate: float) -> Quote:
    lines: list[QuoteLine] = []
    for severity in ("P0", "P1", "P2"):
        failed = [
            r
            for r in results
            if r.applicable and not r.passed and r.severity == severity and r.effort > 0
        ]
        if not failed:
            continue
        hours = sum(r.effort for r in failed)
        lines.append(
            QuoteLine(
                severity=severity,
                count=len(failed),
                hours=round(hours, 1),
                amount=round(hours * rate, 2),
            )
        )
    total_hours = round(sum(line.hours for line in lines), 1)
    total_amount = round(sum(line.amount for line in lines), 2)
    return Quote(lines=lines, hours=total_hours, amount=total_amount)