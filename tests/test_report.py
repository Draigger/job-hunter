import pandas as pd
from openpyxl import load_workbook

from jobhunter.models import OPPORTUNITY_COLUMNS, Opportunity, SearchLogEntry
from jobhunter.report import previous_urls, write_reports

CATEGORIES = ["Full Stack", "Generative AI", "Agentic AI", "Magento", "WordPress"]


def _opp(category, n):
    url = f"https://example.com/{category.replace(' ', '')}/{n}"
    return Opportunity(category=category, title=f"Role {n}", application_url=url, source_url=url)


def test_write_reports_creates_seven_sheets_and_matching_csv(tmp_path):
    opps = [_opp("Full Stack", 1), _opp("Full Stack", 2), _opp("Generative AI", 1)]
    log = [SearchLogEntry(category="Full Stack", query="q", result_count=3)]

    paths = write_reports(opps, log, tmp_path, CATEGORIES)

    assert paths.errors == []
    wb = load_workbook(paths.xlsx)
    assert wb.sheetnames == [
        "ALL OPPORTUNITIES",
        "FULL STACK",
        "GENERATIVE AI",
        "AGENTIC AI",
        "MAGENTO",
        "WORDPRESS",
        "SEARCH LOG",
    ]
    assert wb["FULL STACK"].max_row == 3  # header + 2
    assert wb["MAGENTO"].max_row == 1  # header only

    df = pd.read_csv(paths.csv)
    assert list(df.columns) == list(OPPORTUNITY_COLUMNS.values())
    assert len(df) == 3


def test_previous_urls(tmp_path):
    paths = write_reports([_opp("Magento", 1)], [], tmp_path, CATEGORIES)
    assert previous_urls(paths.csv) == {"https://example.com/Magento/1"}
    assert previous_urls(tmp_path / "missing.csv") == set()
