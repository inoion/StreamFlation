# Streamflation full pipeline. Requires $env:SCRAPEOPS_API_KEY (or a .env file). Each step is resumable.
$ErrorActionPreference = "Stop"
$env:PYTHONIOENCODING = "utf-8"
$py = ".\.venv\Scripts\python.exe"
$day = Get-Date -Format "yyyy-MM-dd"

& $py scripts\crawl_live.py --workers 20          # Phase 1: ~330 basic credits + ~300 for Crunchyroll render_js
& $py scripts\parse_live.py --day $day
& $py scripts\retry_geo.py --day $day             # re-fetch pages that failed the country/currency check
& $py scripts\parse_live.py --day $day
& $py scripts\retry_paid.py --day $day           # PAID: residential/render_js retries (~12-17 credits each)
& $py scripts\parse_live.py --day $day
& $py scripts\wayback.py                           # Phase 2: free, 1 req/s, cached
& $py scripts\macro.py                             # FX / CPI / PPP
& $py scripts\analyze.py                           # Phase 3
& $py scripts\build_report.py                      # Phase 4
& $py scripts\quality_checks.py                    # 10 ScrapeOps credits
