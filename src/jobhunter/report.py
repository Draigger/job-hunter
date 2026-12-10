"""Excel (multi-sheet) and CSV report writers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from jobhunter.dedupe import canonical_url
from jobhunter.models import OPPORTUNITY_COLUMNS, SEARCH_LOG_COLUMNS, Opportunity, SearchLogEntry

XLSX_NAME = "job_hunt_results.xlsx"
CSV_NAME = "job_hunt_results.csv"
ALL_SHEET = "ALL OPPORTUNITIES"
LOG_SHEET = "SEARCH LOG"


@dataclass
class ReportPaths:
    xlsx: Path | None
    csv: Path | None
    errors: list[str]


def _frame(opportunities: list[Opportunity]) -> pd.DataFrame:
    return pd.DataFrame(
        [o.to_row() for o in opportunities], columns=list(OPPORTUNITY_COLUMNS.values())
    )


def write_reports(
    opportunities: list[Opportunity],
    search_log: list[SearchLogEntry],
    output_dir: Path,
    category_names: list[str],
) -> ReportPaths:
    """Write the XLSX workbook and CSV. A failure in one does not stop the other."""
    output_dir.mkdir(parents=True, exist_ok=True)
    df_all = _frame(opportunities)
    df_log = pd.DataFrame(
        [e.to_row() for e in search_log], columns=list(SEARCH_LOG_COLUMNS.values())
    )
    errors: list[str] = []

    xlsx_path: Path | None = output_dir / XLSX_NAME
    try:
        with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
            df_all.to_excel(writer, sheet_name=ALL_SHEET, index=False)
            for name in category_names:
                df_all[df_all["Category"] == name].to_excel(
                    writer, sheet_name=name.upper()[:31], index=False
                )
            df_log.to_excel(writer, sheet_name=LOG_SHEET, index=False)
    except (OSError, ValueError) as exc:  # e.g. the workbook is open in Excel
        errors.append(f"Excel report failed: {exc}")
        xlsx_path = None

    csv_path: Path | None = output_dir / CSV_NAME
    try:
        df_all.to_csv(csv_path, index=False, encoding="utf-8")
    except OSError as exc:
        errors.append(f"CSV report failed: {exc}")
        csv_path = None

    return ReportPaths(xlsx=xlsx_path, csv=csv_path, errors=errors)


def previous_urls(csv_path: Path) -> set[str]:
    """Canonical application URLs from an earlier CSV report, if one exists."""
    if not csv_path.exists():
        return set()
    df = pd.read_csv(csv_path, dtype=str, keep_default_na=False)
    if "Application URL" not in df.columns:
        return set()
    return {canonical_url(u) for u in df["Application URL"] if u}
