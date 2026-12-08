# Streamflation

**How much does the same streaming plan cost around the world, and are prices rising faster than inflation?**

Streamflation checks the public pricing pages of 14 streaming services in 27 countries, collects their price
history back to 2023 from the Wayback Machine, and compares each price change with local inflation.

Services: Netflix, Spotify, YouTube Premium, Apple Music, Apple TV, Disney+, Deezer, TIDAL, HBO Max, Paramount+,
Crunchyroll, plus three US-only services: YouTube TV, Hulu + Live TV and Peacock.

## What it found (run of 5 Dec 2026)

- Of 77 prices we could track over the last 12 months, **41 went up**, and all 41 rose faster than local inflation.
- The typical (median) rise was **+6.7%**, while inflation in the same countries was **2.8%**.
- YouTube Premium costs **$20.96** a month in Switzerland and **$1.60** in India, **13 times more**.
- Peacock Premium (US) went from $10.99 to $12.99 in a year (+18%).

You don't need to run anything to see the results: open
[`data/outputs/report.html`](data/outputs/report.html) in a browser, or open the CSV files in Excel or Google Sheets.

## The output files

All results are in `data/outputs/`.

| File | What's inside |
|---|---|
| `league_table.csv` | **Start here.** One main plan per service per country: local price, price in USD, price adjusted for purchasing power, whether tax is included, and rank |
| `rises_vs_inflation.csv` | How much each price changed in the last 12 months, next to local inflation |
| `spread_by_plan.csv` | The cheapest and most expensive country for each plan, and the gap between them |
| `price_history.csv` | Every price we saw, today and archived. `suspect_promo=1` marks prices that look like a promo |
| `not_shown_live.csv` | Every service and country we could **not** price, and why |
| `report.html` | Interactive charts and tables |
| `quality_report.md` | Re-checks of a random sample of prices |

## Run it yourself

You need **Python 3.11+** and a **[ScrapeOps](https://scrapeops.io) API key** (there's a free plan). ScrapeOps fetches
each pricing page from inside the right country, so you see the local price.

### 1. Get the code and install

```bash
git clone https://github.com/inoion/StreamFlation.git
cd StreamFlation
python -m venv .venv
```

Windows:
```powershell
.\.venv\Scripts\pip install -r requirements.txt
```

macOS / Linux:
```bash
.venv/bin/pip install -r requirements.txt
```

### 2. Add your API key

Copy the example file and put your key in it:

```bash
cp .env.example .env          # Windows: copy .env.example .env
```

Then open `.env` and replace `your_scrapeops_api_key_here` with your key. The `.env` file is ignored by git,
so your key is never uploaded. The code never prints or saves it.

### 3. Run

Windows:
```powershell
.\run_all.ps1
```

macOS / Linux:
```bash
bash run_all.sh
```

A full run takes about 15-30 minutes. If it stops halfway, just run it again: pages already downloaded today
are reused, so you don't pay for them twice.

### Running only one part

Each step is a normal Python script, so you can run just what you need:

```bash
python scripts/crawl_live.py --services netflix,spotify --countries us,in,ch   # fetch a few pages
python scripts/parse_live.py --day 2026-12-05                                  # read prices from them
python scripts/analyze.py                                                      # rebuild the CSVs
python scripts/build_report.py                                                 # rebuild report.html
```

`wayback.py`, `macro.py`, `analyze.py` and `build_report.py` are free: they don't use ScrapeOps.

## What a run costs

| Step | Credits |
|---|---|
| Live pages for 12 services (1 credit each) | about 330 |
| Crunchyroll (needs JavaScript rendering) | about 300 |
| Retries for pages served from the wrong country | about 30 |
| Paid retries for YouTube Premium and Crunchyroll | about 150-250 |
| Quality checks | about 20 |
| Wayback Machine, exchange rates, World Bank data | free |

So about **800-900 credits** for a full fresh run.

## How it works

1. **Live prices**: each service's public pricing page is fetched from inside each country.
2. **Reading the price**: a parser per service finds the plan name and the price next to it. It also checks that
   the currency belongs to that country. A US price shown to an Indian visitor is thrown out, not converted.
3. **History**: archived copies of the same pages are pulled from the Wayback Machine, one per quarter since 2023.
4. **Context**: exchange rates come from the European Central Bank, and inflation and purchasing power from the
   World Bank.
5. **Analysis**: prices are converted to USD, ranked, and each 12-month change is put next to local inflation.

Full details and known limits: [METHODOLOGY.md](METHODOLOGY.md).

## House rules the code follows

- **Public pages only.** No logins, sign-ups, payment forms or CAPTCHA solving.
- **No guessing.** If a page doesn't clearly show a local price, the gap goes into `not_shown_live.csv` with the
  reason. No price is ever filled in or estimated.
- **A price change needs proof.** We only say a price changed when two dated observations of the same plan show it.
- **Polite crawling.** At most one request every 2 seconds per site (1 per second for archive.org). Every page
  downloaded is saved (gzipped) in `data/raw/`, so any number can be traced back to its source.

## Project layout

```
src/streamflation/    settings (countries, services), fetching, price parsers, tax rules, database
scripts/              the pipeline steps, in the order listed in run_all.ps1 / run_all.sh
scripts/dev/          small helpers used while debugging parsers
data/outputs/         the results (CSV, report.html)
data/raw/             downloaded pages (created when you run it, not in git)
```

## Known limits

- Some services hide prices in some countries, or only show a promo price. Those are listed as not shown.
- Price history depends on what the Wayback Machine saved, so not every country has a 12-month change.
- Prices are what a new customer sees on the public page. Existing subscribers may pay something different.
