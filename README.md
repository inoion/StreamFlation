# Streamflation

**What does the same streaming plan cost around the world, and are prices rising faster than inflation?**

Streamflation reads the public pricing pages of 14 streaming services in 27 countries, collects their price history
back to 2023 from the Wayback Machine, and puts every price change next to local inflation.

Services: Netflix, Spotify, YouTube Premium, Apple Music, Apple TV, Disney+, Deezer, TIDAL, HBO Max, Paramount+ and
Crunchyroll, plus three US-only services: YouTube TV, Hulu + Live TV and Peacock.

Countries: US, CA, MX, BR, AR, CL, CO, GB, DE, FR, ES, IT, NL, PL, SE, CH, RO, HU, IN, JP, KR, ID, SG, TH, IL, AU, NZ.

---

## What it found

From the run of 5 December 2026:

- Of 77 prices we could track over the last 12 months, **41 went up**, and all 41 rose faster than local inflation.
- The median rise was **+6.7%**. Median inflation in the same countries was **2.8%**.
- YouTube Premium costs **$20.96** a month in Switzerland and **$1.60** in India: **13 times more**.
- Spotify Premium is 12.5× apart (Switzerland vs India), but only 3× after adjusting for purchasing power.
- Peacock Premium (US) went from $10.99 to $12.99 in a year (+18%).

The 77 tracked prices cover 6 services, not all 14: only some services have country pages that the Wayback Machine
archived well enough to build a history.

**You don't need to run anything to see the results.** Open [`data/outputs/report.html`](data/outputs/report.html)
in a browser, or open the CSV files below in Excel or Google Sheets.

![The interactive report: price of one plan in every country, and price rises vs inflation](data/outputs/screenshots/06_report.png)

---

## The output files

Everything is in `data/outputs/`.

| File | What's inside |
|---|---|
| `league_table.csv` | **Start here.** One main plan per service per country: local price, USD price, price adjusted for purchasing power, tax status and rank |
| `rises_vs_inflation.csv` | How much each price changed in the last 12 months, next to local inflation |
| `spread_by_plan.csv` | Cheapest and most expensive country for each plan, and the gap between them |
| `price_history.csv` | Every price we saw, live and archived. `suspect_promo=1` marks prices that look like a promo |
| `not_shown_live.csv` | Every service and country we could **not** price, and why |
| `coverage_matrix_usd.csv` | Service × country grid of USD prices, to see coverage at a glance |
| `report.html` | Interactive charts and tables |
| `quality_report.md` | Re-checks of random prices, to show the numbers hold up |
| `screenshots/` | PNG screenshots of a real run, used in this README |

---

## Run it yourself

### What you need

- **Python 3.11 or newer**
- A **ScrapeOps API key**. The pipeline uses the [ScrapeOps](https://scrapeops.io) proxy API to load each pricing
  page as a visitor from that country would see it. There's a free tier to try it.

### 1. Get the code

```bash
git clone https://github.com/inoion/StreamFlation.git
cd StreamFlation
python -m venv .venv
```

### 2. Install the packages

Windows:
```powershell
.\.venv\Scripts\pip install -r requirements.txt
```

macOS / Linux:
```bash
.venv/bin/pip install -r requirements.txt
```

### 3. Add your API key

```bash
cp .env.example .env          # Windows: copy .env.example .env
```

Open `.env` and replace `your_scrapeops_api_key_here` with your own key. You can also set `SCRAPEOPS_API_KEY` as an
environment variable instead.

`.env` is git-ignored, so your key never gets committed. The code never prints, logs or saves it.

### 4. Run the full pipeline

Windows:
```powershell
.\run_all.ps1
```

macOS / Linux:
```bash
bash run_all.sh
```

A full run takes about 15-30 minutes. If it stops halfway, run it again: pages already downloaded that day are
reused, so you don't pay for them twice.

![Setup in PowerShell](data/outputs/screenshots/01_setup.png)

### 5. Look at the results

Open `data/outputs/report.html`, or `data/outputs/league_table.csv` in a spreadsheet.

When the run ends, `analyze.py` prints the cheapest and priciest country for each plan:

![analyze.py output](data/outputs/screenshots/04_parse_analyze.png)

and `quality_checks.py` re-fetches 10 random prices to confirm they still match:

![quality check output](data/outputs/screenshots/05_quality_check.png)

---

## Try a small run first

Each step is a normal Python script. To test your setup on a few pages (about 6 credits):

```bash
python scripts/crawl_live.py --services netflix,spotify --countries us,in,ch
python scripts/parse_live.py --day YYYY-MM-DD      # today's date
python scripts/analyze.py
python scripts/build_report.py
```

On Windows, use `.\.venv\Scripts\python` instead of `python` if the virtual environment isn't activated.

---

## What each step does

| Step | Script | Cost |
|---|---|---|
| 1. Fetch live pricing pages from each country | `crawl_live.py` | 1 credit a page; Crunchyroll 11-17 (needs JavaScript rendering) |
| 2. Read prices from the saved pages | `parse_live.py` | free |
| 3. Retry pages served from the wrong country | `retry_geo.py` | 1 credit a page |
| 4. Retry YouTube Premium and Crunchyroll with heavier options | `retry_paid.py` | about 12-17 credits a page |
| 5. Collect price history from the Wayback Machine | `wayback.py` | free (cached, 1 request per second) |
| 6. Exchange rates, inflation, purchasing power | `macro.py` | free (ECB, World Bank) |
| 7. Build the CSV tables | `analyze.py` | free |
| 8. Build the HTML report | `build_report.py` | free |
| 9. Re-check 10 random prices | `quality_checks.py` | about 20 credits |

**A fresh full run costs about 800-900 ScrapeOps credits.** Re-running steps 5-8 costs nothing.

Step 5 asks the Wayback Machine's CDX API for every unique saved copy of a pricing page, then reads one copy per
quarter with the same parsers used for live pages:

![Wayback CDX lookup: 160 unique captures of one Spotify page since 2023](data/outputs/screenshots/03_wayback_cdx.png)

---

## How it keeps the data honest

- **Country check.** A proxy saying "Turkey" isn't proof. Every country was first tested with an IP lookup through
  the proxy, and 18 countries whose exit IP landed elsewhere were dropped. Every price must also be in the country's
  local currency, or the page is rejected.

  ![Geo check: the proxy exit IP is confirmed in Switzerland before any price is trusted](data/outputs/screenshots/02_geo_check.png)

- **No guessing.** If a page doesn't clearly show a local price, the gap goes into `not_shown_live.csv` with a reason.
  No price is ever estimated or filled in.
- **A change needs proof.** A price change is only claimed when two dated observations of the same plan show it.
- **Promos are caught.** Archived prices well below the usual price are flagged `suspect_promo` and never used as the
  starting point of a change. The Disney+ parser skips promo banners in several languages.
- **Public pages only.** No logins, sign-ups, payment forms or CAPTCHA solving.
- **Polite crawling.** At most 1 request every 2 seconds per site, 1 per second to archive.org.
- **Traceable.** Every downloaded page is saved gzipped in `data/raw/`, so any number can be traced to its source.

Full method, sources and limits: [METHODOLOGY.md](METHODOLOGY.md).

---

## Known limits

- No African country: the proxy couldn't reliably reach any of the ones we tried.
- DAZN is excluded: its prices need a login. Prime Video is excluded: it's mostly bundled with Amazon Prime.
- Price history depends on what the Wayback Machine saved, so not every country has a 12-month change.
- Prices are what a new customer sees on the public page. Existing subscribers may pay something different.
- Some services hide prices or show only promos in some countries. Those are listed as not shown.

---

## Project layout

```
src/streamflation/    settings (countries, services, URLs), fetching, price parsers, tax rules, database
scripts/              the pipeline steps, in the order of run_all.ps1 / run_all.sh
scripts/dev/          small helpers used while debugging parsers
data/outputs/         the results (CSV files, report.html, screenshots/)
data/raw/             downloaded pages (created when you run it, not in git)
```

## Adding a service or a country

- **Service:** add an entry with its URL rule to `SERVICES` in `src/streamflation/config.py`, then a parser function
  in `src/streamflation/parsers.py` and register it in `PARSERS`.
- **Country:** add it to `COUNTRIES` in `config.py`, but first check that the proxy exit really lands there, for
  example by fetching `https://ipinfo.io/json` through it.

## Found a wrong price?

Open an issue with the service, country and what you see. Every price links to a saved page, so it's quick to check.

---

## Screenshots

All images are in [`data/outputs/screenshots/`](data/outputs/screenshots/), captured from a real run (API key masked):

| File | Shows |
|---|---|
| `01_setup.png` | Setup: virtual environment, packages, `.env` key, full run |
| `02_geo_check.png` | Country check through the proxy, then a live Spotify India page |
| `03_wayback_cdx.png` | Wayback Machine CDX lookup for price history |
| `04_parse_analyze.png` | `parse_live.py` and `analyze.py` output: cheapest and priciest country per plan |
| `05_quality_check.png` | `quality_checks.py`: 10 random prices re-fetched, 10/10 matched |
| `06_report.png` | The interactive `report.html` |
