from jobhunter.dedupe import canonical_url, dedupe, is_listing_page
from jobhunter.models import Opportunity


def _opp(url, title="Dev", company="Acme"):
    return Opportunity(
        category="Full Stack", title=title, company=company, application_url=url, source_url=url
    )


def test_canonical_url_strips_tracking_and_www():
    a = canonical_url("https://www.example.com/jobs/123/?utm_source=x&ref=abc")
    b = canonical_url("https://example.com/jobs/123")
    assert a == b


def test_dedupe_by_url_and_by_company_title():
    opps = [
        _opp("https://example.com/jobs/1"),
        _opp("https://www.example.com/jobs/1/?utm_medium=y"),  # same URL
        _opp("https://other.com/x", title="DEV", company="acme"),  # same company + title
        _opp("https://other.com/y", title="Backend Dev"),
    ]
    unique, removed = dedupe(opps)
    assert removed == 2
    assert [o.application_url for o in unique] == [
        "https://example.com/jobs/1",
        "https://other.com/y",
    ]


def test_unknown_company_does_not_collapse_different_urls():
    opps = [_opp("https://a.com/1", company="N/A"), _opp("https://a.com/2", company="N/A")]
    assert dedupe(opps)[1] == 0


def test_is_listing_page():
    assert is_listing_page("https://www.naukri.com/full-stack-developer-jobs-in-remote")
    assert is_listing_page("https://www.remoterocketship.com/country/india/jobs/full-stack")
    assert is_listing_page("https://www.indeed.com/jobs?q=react")
    assert not is_listing_page("https://wellfound.com/jobs/3012345-full-stack-engineer")
