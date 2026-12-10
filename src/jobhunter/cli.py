"""Command-line interface: ``jobhunter search``."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Annotated

import typer

from jobhunter import __version__
from jobhunter.config import get_settings
from jobhunter.dedupe import canonical_url
from jobhunter.pipeline import run
from jobhunter.profile import load_profile
from jobhunter.report import CSV_NAME, previous_urls, write_reports
from jobhunter.search.tavily import TavilyClient

app = typer.Typer(
    help="Search live developer jobs and build Excel/CSV reports.", no_args_is_help=True
)


def _version(value: bool) -> None:
    if value:
        typer.echo(f"jobhunter {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool, typer.Option("--version", callback=_version, is_eager=True, help="Show version.")
    ] = False,
) -> None:
    """jobhunter command-line tool."""


@app.command()
def categories(
    profile: Annotated[Path | None, typer.Option(help="Custom profile YAML.")] = None,
) -> None:
    """List the configured search categories."""
    for key, cat in load_profile(profile).categories.items():
        typer.echo(f"{key:<10} {cat.name}  ({len(cat.queries)} queries, {len(cat.skills)} skills)")


@app.command()
def search(
    category: Annotated[
        list[str] | None,
        typer.Option("--category", "-c", help="Category key; repeat for several. Default: all."),
    ] = None,
    max_per_category: Annotated[int, typer.Option("--max", min=1, max=25)] = 5,
    output_dir: Annotated[Path | None, typer.Option(help="Where to write the reports.")] = None,
    profile: Annotated[Path | None, typer.Option(help="Custom profile YAML.")] = None,
    allow_listing_pages: Annotated[
        bool, typer.Option(help="Keep search/category pages, not just individual listings.")
    ] = False,
) -> None:
    """Run a live search and write job_hunt_results.xlsx and .csv."""
    settings = get_settings()
    if settings.tavily_api_key is None:
        typer.secho("TAVILY_API_KEY is not set. Add it to your environment or .env.", fg="red")
        raise typer.Exit(code=2)

    prof = load_profile(profile)
    keys = category or list(prof.categories)
    unknown = [k for k in keys if k not in prof.categories]
    if unknown:
        typer.secho(
            f"Unknown category: {', '.join(unknown)}. See `jobhunter categories`.", fg="red"
        )
        raise typer.Exit(code=2)

    out_dir = output_dir or settings.output_dir
    earlier = previous_urls(out_dir / CSV_NAME)

    client = TavilyClient(
        settings.tavily_api_key.get_secret_value(), search_depth=settings.search_depth
    )
    result = run(
        client,
        prof,
        keys,
        max_per_category=max_per_category,
        results_per_query=settings.results_per_query,
        allow_listing_pages=allow_listing_pages,
    )
    names = [prof.categories[k].name for k in keys]
    all_names = [c.name for c in prof.categories.values()]  # every sheet, even if empty
    paths = write_reports(result.opportunities, result.search_log, out_dir, all_names)

    per_cat = Counter(o.category for o in result.opportunities)
    per_type = Counter(o.opportunity_type for o in result.opportunities)
    typer.secho("\nJOB HUNT COMPLETED", bold=True)
    typer.echo(f"Total opportunities: {len(result.opportunities)}")
    for name in names:
        flag = "" if per_cat[name] >= max_per_category else "  (fewer than target)"
        typer.echo(f"  {name}: {per_cat[name]}{flag}")
    typer.echo("Opportunity types: " + ", ".join(f"{t}: {n}" for t, n in per_type.items()))
    typer.echo(f"Duplicates removed: {result.duplicates_removed}")
    typer.echo(f"Search/category pages skipped: {result.listing_pages_skipped}")
    if earlier:
        new = sum(canonical_url(o.application_url) not in earlier for o in result.opportunities)
        typer.echo(f"New since last run: {new}")
    typer.echo("Status is UNKNOWN for all rows: open each link to confirm it is still active.")
    for err in result.errors + paths.errors:
        typer.secho(f"! {err}", fg="yellow")
    if paths.xlsx:
        typer.echo(f"XLSX: {paths.xlsx.resolve()}")
    if paths.csv:
        typer.echo(f"CSV:  {paths.csv.resolve()}")
    if not (paths.xlsx or paths.csv):
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
