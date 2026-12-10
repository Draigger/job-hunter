# jobhunter

[![CI](https://github.com/Draigger/job-hunter/actions/workflows/ci.yml/badge.svg)](https://github.com/Draigger/job-hunter/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

A command-line tool that searches the live web for developer jobs and freelance work, matches each opportunity against a candidate profile, and produces a ready-to-review **Excel workbook and CSV**.

It covers five tracks out of the box: **Full Stack, Generative AI, Agentic AI, Magento and WordPress**, targeting roles in India or remote roles open to India. All of it is configurable in one YAML file.

## Features

- **Live search** through the [Tavily](https://tavily.com) search API, with primary and fallback queries per category.
- **Stops early.** Fallback queries only run when a category is still below its target, so API usage stays low.
- **Skips search pages.** URLs like `…-jobs-in-remote` or `/jobs?q=` are dropped so the report links to individual listings.
- **Removes duplicates** by canonical URL (tracking parameters and `www` stripped) and by company + title, across categories.
- **Experience match:** `MATCH` / `POSSIBLE` / `ABOVE_TARGET` / `UNKNOWN`, parsed from phrases like "2-4 yrs", "5+ years", "Senior".
- **Technical match:** `HIGH` / `MEDIUM` / `LOW`, with the matched skills listed in the notes.
- **Reports:** a 7-sheet workbook (all results, one sheet per category, search log) and a UTF-8 CSV with the same 25 columns.
- **No made-up data.** Anything not present in the source is written as `N/A` or `UNKNOWN`. Status stays `UNKNOWN` until you open the link yourself.

## How it works

```mermaid
flowchart LR
    P[profile.yaml<br/>skills + queries] --> S[Tavily search]
    S --> F[Filter search/category pages]
    F --> N[Normalize to Opportunity]
    N --> D[Deduplicate]
    D --> M[Experience + technical match]
    M --> R[XLSX + CSV reports]
```

## Quick start

```bash
git clone https://github.com/Draigger/job-hunter.git
cd job-hunter
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -e .

cp .env.example .env          # then put your TAVILY_API_KEY in .env
```

## Usage

```bash
jobhunter categories                       # list configured categories
jobhunter search                           # all categories, up to 5 each
jobhunter search -c genai -c agentic       # selected categories
jobhunter search --max 10 --output-dir out # more results, custom folder
jobhunter search --profile my_profile.yaml # your own skills and queries
```

Example output:

```
JOB HUNT COMPLETED
Total opportunities: 9
  Generative AI: 5
  Agentic AI: 4  (fewer than target)
Opportunity types: JOB: 6, FREELANCE: 2, OTHER: 1
Duplicates removed: 3
Search/category pages skipped: 7
XLSX: .../job-results/job_hunt_results.xlsx
CSV:  .../job-results/job_hunt_results.csv
```

A sample of the CSV output is in [`examples/sample_results.csv`](examples/sample_results.csv).

## Customizing the profile

The default profile is [`src/jobhunter/data/profile.yaml`](src/jobhunter/data/profile.yaml). Copy it, then change the candidate's experience, skills per category, and search queries:

```yaml
categories:
  genai:
    name: Generative AI
    queries: [Generative AI Developer India remote, LLM Developer RAG India]
    fallback_queries: [GenAI Developer freelance India]
    skills: [LLM, RAG, LangChain, Python, OpenAI]
```

## Gemini CLI integration (optional)

The original agent version of this project runs inside the Gemini CLI, using the Tavily MCP server. There, Gemini reads each listing and fills in fields like salary and responsibilities. See [`integrations/gemini/`](integrations/gemini/):

1. Copy `settings.example.json` to `.gemini/settings.json` and set `TAVILY_API_KEY` in your environment.
2. Copy `SKILL.md` to `.gemini/skills/job-hunter/SKILL.md`.
3. In the Gemini CLI, type `job hunt`.

## Development

```bash
pip install -e ".[dev]"
pre-commit install
ruff check . && ruff format --check .
pytest --cov=jobhunter
```

Project layout:

```
src/jobhunter/
  cli.py          Typer CLI
  config.py       settings from env / .env
  models.py       Opportunity + SearchLogEntry and report columns
  profile.py      profile loading
  search/tavily.py  Tavily API client
  pipeline.py     search -> normalize -> dedupe -> match
  matching.py     experience + technical matching rules
  dedupe.py       canonical URLs, listing-page detection, dedupe
  report.py       XLSX + CSV writers
tests/            pytest suite (HTTP mocked with `responses`)
```

## Roadmap

- Open each listing page (Tavily extract) to confirm it is still active and fill in salary, dates and responsibilities.
- Optional LLM-based field extraction (Claude / Gemini) behind a flag.
- Store results in SQLite so a refresh can report new and closed listings.
- Scheduled runs through GitHub Actions with the report as an artifact.

## License

[MIT](LICENSE)
