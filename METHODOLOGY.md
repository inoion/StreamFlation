# Streamflation 2026: methodology

## What was measured
The monthly price of streaming plans in 27 countries, read from each service's public pricing or help page on
**5 December 2026**, plus archived copies of the same pages from the Wayback Machine (2023 to Nov 2026).
No logins, sign-up flows, payment forms or CAPTCHAs were used.

## Countries (27)
US, CA, MX, BR, AR, CL, CO, GB, DE, FR, ES, IT, NL, PL, SE, CH, RO, HU, IN, JP, KR, ID, SG, TH, IL, AU, NZ.
Each was kept only after a check (ipinfo.io through the proxy) showed that the ScrapeOps exit IP really was in that
country. **Dropped because the proxy exit fell back to another country:** TR, NG, ZA, EG, AE, SA, PH, KE, PK, VN, MY,
UA, CZ, TW, HK, PE, MA, RU. As a result there is **no African country** in the sample.

## Services (14) and the plan compared
| Service | Headline plan in the league table | Page used | How the country is chosen |
|---|---|---|---|
| Netflix | Standard (no ads) | help.netflix.com "Plans and Pricing" | IP (page states the currency) |
| Spotify | Premium Individual ("Standard" in tiered markets such as IN) | spotify.com/{cc}/premium | URL path |
| YouTube Premium | Individual, monthly | youtube.com/premium?gl={CC} | IP + YouTube's `gl` parameter |
| Apple Music | Individual | apple.com/{cc}/apple-music | URL path |
| Apple TV | Monthly | apple.com/{cc}/apple-tv | URL path |
| Deezer | Premium | deezer.com/en/offers | IP |
| TIDAL | Individual | tidal.com/pricing | IP |
| Disney+ | Premium (no ads), regular price after any intro offer | disneyplus.com/{locale} | URL path |
| HBO Max | Cheapest monthly plan ("plans from") | hbomax.com/{cc}/{lang} | URL path |
| Paramount+ | Cheapest monthly plan ("plans from") | paramountplus.com/{cc}/ | URL path |
| YouTube TV | Base plan (US anchor) | tv.youtube.com/welcome | US only |
| Hulu | Hulu + Live TV with ads (US anchor) | hulu.com/welcome | US only |
| Peacock | Premium (with ads) | peacocktv.com help article "How much does a Peacock subscription cost?" | US only |
| Crunchyroll | Fan, monthly | crunchyroll.com/premium (JavaScript-rendered) | IP |

**Excluded:** Prime Video (bundled with Amazon Prime; a standalone price appears in only a few countries) and DAZN
(the plan page loads prices from a private API even with JavaScript rendering, and its help-centre pricing article
redirects to a sign-in page; logins are out of scope).

## Fetching
- Live pages: ScrapeOps proxy API with the `country` parameter (1 credit per page). 1 request per 2 s per domain.
- Paid options, approved by the project owner and used only where basic requests cannot show the price:
  Crunchyroll with `render_js` + `wait=8000` (11-17 credits/page) and YouTube Premium retries with `residential`
  (about 12 credits/page). Costs were measured with the ScrapeOps account endpoint.
- The key is read from the `SCRAPEOPS_API_KEY` environment variable (or a git-ignored `.env`; see `.env.example`).
- Every response is saved gzipped under `data/raw/<source>/<date>/`; re-fetches keep earlier attempts.
- Every request is logged in the `fetch_log` table.

## Country verification (geo check)
A price is stored only when the page is clearly for that country:
- the price must be in the country's local currency (symbol or ISO code);
- Netflix: the page's "Pricing (currency)" label must match;
- Apple: a page without the country suffix in its title (the US page) is rejected for other countries;
- for dollar/peso countries served by IP, a plan vector identical to the US page is rejected.
Pages that fail are re-fetched up to twice. Remaining failures are recorded in `not_shown` with the reason.
Some services really do bill in a foreign currency in some countries (Netflix and Deezer in Romania in EUR; Deezer in
ID/TH/IL/NZ in USD). These are recorded as not shown, because the page itself cannot prove which country it was for.

## Taxes
The price is stored exactly as shown. `tax_included` records how we know whether tax is in it:
`yes_stated` (page says so), `yes_law` (consumer prices must include VAT/GST in that country), `no_stated` (page says
"+ tax"), `no_custom` (US/CA, prices shown before sales tax), `unknown`. For pre-tax prices the league table also gives
`usd_incl_min_tax_est`, using only the national minimum rate (CA GST 5%, AR VAT 21%, US 0%), clearly labelled
as an estimate. Sub-national taxes are not modelled.

## Currency conversion and purchasing power
- FX: one date for everything, **4 Dec 2026** (last ECB business day before the crawl). Frankfurter (ECB reference
  rates) for 20 currencies; ARS, CLP and COP from the open fawazahmed0 currency-api for the same date (ECB doesn't
  publish them).
- PPP: World Bank `PA.NUS.PPP` (local currency per international dollar), latest year per country (2025).
  "PPP-adjusted" = local price ÷ PPP factor.

## Inflation
World Bank `FP.CPI.TOTL.ZG`, annual average % change. Calendar-2026 CPI does not exist yet, so the comparison uses the
**latest full year available (2025 for most countries)**, and the year is shown next to every figure. The IMF
DataMapper API refused our identified client (HTTP 403), so IMF 2026 estimates are not used.

## Price changes
- "12-month change" = last observation between 1 Jul and 31 Dec 2025 (normally a Wayback capture) compared with the
  live price on 5 Dec 2026, same plan, same currency.
- A change is only claimed when two dated observations support it. Missing quarters are not interpolated.

## History (Wayback Machine)
CDX API (`collapse=digest`, status 200, HTML only) for 2023–2026; the last capture in each calendar quarter is fetched
in raw `id_` mode at most 1 request per second (backoff on 429/503) and parsed with the same parsers as the live pages.
Archived rows get parse_confidence × 0.9. Only services with a country-specific URL have country history: Spotify,
Apple Music, Apple TV and Disney+. Netflix, YouTube TV and Peacock history is US-only. Crunchyroll has no
history (archived copies of a JavaScript page contain no prices).
Result: 1,561 quarters had a capture, 1,019 parsed to a price (65%); 2,707 archived price rows in total.
79 plan-country pairs have both a late-2025 and a live observation (Spotify 25, Apple Music 22, Disney+ 16, Apple TV 15, Netflix US 1).

## Known limitations
- YouTube Premium: datacenter exits were often served another country's prices; residential retries fixed this
  (26 countries). South Korea shows only Premium Lite, so it has no Individual price.
- Crunchyroll: India and Indonesia show annual prices only (stored as annual plans, not in the monthly league table);
  Colombia, New Zealand, South Korea, Israel and Japan showed no local-currency monthly price.
- TIDAL: the site returned HTTP 500 to the proxy for 15 countries.
- HBO Max and Paramount+ compare the cheapest monthly plan ("plans from"), which may carry ads in some countries.
- Disney+: archived and live pages often show promos ("from X for 6 months", "for 2 months", discount notices). The
  parser skips promo banners and discount text and prefers the price shown "then/after" the promo. Argentina and Chile
  show only a 6-month "from" price on 5 Dec 2026, so no regular monthly price is recorded there.
- Archived prices under 80% of the median for the same plan and country are flagged `suspect_promo` (129 of 3,252
  rows). They stay in `price_history.csv` but are never used as the base of a price change.
- Spotify India changed its plan lineup between Dec 2025 and Jun 2026, so no change is claimed there.
- Apple Music plan labels come from price rank among the plan cards (student < individual < family).
- See `data/outputs/quality_report.md` for the checks, and `not_shown_live.csv` for every gap and its reason.

## Reproduce
```powershell
python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt
$env:SCRAPEOPS_API_KEY = "<your key>"   # or copy .env.example to .env
.\run_all.ps1
```
Outputs: `data/outputs/league_table.csv`, `price_history.csv`, `rises_vs_inflation.csv`, `spread_by_plan.csv`,
`report.html`, `quality_report.md`. The database is `data/streamflation.sqlite`.
