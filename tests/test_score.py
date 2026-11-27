from siteclinic.checks import run_all
from siteclinic.pricing import build_quote
from siteclinic.score import compute_scores

from .conftest import bad_site, good_site


def test_good_site_scores_100():
    site = good_site()
    scores = compute_scores(run_all(site.main, site))
    assert scores.overall == 100.0
    assert all(category.score == 100.0 for category in scores.categories)


def test_bad_site_scores_low_and_has_quote():
    site = bad_site()
    results = run_all(site.main, site)
    scores = compute_scores(results)
    assert scores.overall is not None and scores.overall < 60

    quote = build_quote(results, rate=300)
    assert quote.hours > 0
    assert quote.amount == round(quote.hours * 300, 2)
    assert [line.severity for line in quote.lines] == ["P0", "P1", "P2"]


def test_inapplicable_checks_do_not_drag_scores():
    site = good_site()
    results = run_all(site.main, site)
    for result in results:
        if result.id in ("cert_expiry", "hsts", "mixed_content"):
            result.applicable = False
    scores = compute_scores(results)
    assert scores.overall == 100.0


def test_empty_quote_when_nothing_fails():
    site = good_site()
    quote = build_quote(run_all(site.main, site), rate=500)
    assert quote.lines == []
    assert quote.amount == 0
    assert quote.hours == 0