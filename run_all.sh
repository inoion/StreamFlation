#!/usr/bin/env bash
# Streamflation full pipeline for macOS / Linux. Same steps as run_all.ps1.
# Needs SCRAPEOPS_API_KEY in your environment or in a .env file. Every step is resumable.
set -euo pipefail
export PYTHONIOENCODING=utf-8
PY="${PY:-.venv/bin/python}"
DAY="$(date +%Y-%m-%d)"

"$PY" scripts/crawl_live.py --workers 20        # live pricing pages (~630 credits)
"$PY" scripts/parse_live.py --day "$DAY"
"$PY" scripts/retry_geo.py --day "$DAY"         # retry pages served from the wrong country
"$PY" scripts/parse_live.py --day "$DAY"
"$PY" scripts/retry_paid.py --day "$DAY"        # paid retries: residential / render_js
"$PY" scripts/parse_live.py --day "$DAY"
"$PY" scripts/wayback.py                        # price history, free
"$PY" scripts/macro.py                          # exchange rates, inflation, PPP
"$PY" scripts/analyze.py                        # builds the CSVs
"$PY" scripts/build_report.py                   # builds report.html
"$PY" scripts/quality_checks.py                 # spot checks (~20 credits)
