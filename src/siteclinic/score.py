"""Category and overall scoring."""

from __future__ import annotations

from .models import CATEGORIES, CategoryScore, CheckResult, Scores


def compute_scores(results: list[CheckResult]) -> Scores:
    categories: list[CategoryScore] = []
    weighted = 0.0
    total_weight = 0.0

    for key, category_weight in CATEGORIES:
        items = [r for r in results if r.category == key and r.applicable]
        if not items:
            categories.append(CategoryScore(key, None, 0, 0))
            continue
        weight_sum = sum(r.weight for r in items)
        passed_weight = sum(r.weight for r in items if r.passed)
        score = round(100 * passed_weight / weight_sum, 1) if weight_sum else None
        categories.append(
            CategoryScore(
                key=key,
                score=score,
                passed=sum(1 for r in items if r.passed),
                total=len(items),
            )
        )
        if score is not None:
            weighted += score * category_weight
            total_weight += category_weight

    overall = round(weighted / total_weight, 1) if total_weight else None
    return Scores(categories=categories, overall=overall)