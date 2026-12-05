"""Phase 3: analysis. Reads SQLite, computes views with DuckDB, writes data/outputs/*.csv.

Prices stay in local currency in the database; USD and PPP views are computed here only.
"""
import sqlite3
import sys

import duckdb
import pandas as pd

sys.path.insert(0, "src")
from streamflation.config import fx_date, live_date  # noqa: E402
from streamflation.tax import MIN_TAX_RATE  # noqa: E402

OUT = "data/outputs"

# One headline plan per service for cross-country comparison (same tier, same ad type).
HEADLINE = {
    "netflix:standard": "Netflix Standard (no ads)",
    "spotify:individual": "Spotify Premium Individual",
    "ytpremium:individual": "YouTube Premium Individual",
    "applemusic:individual": "Apple Music Individual",
    "appletv:monthly": "Apple TV (monthly)",
    "deezer:premium": "Deezer Premium",
    "tidal:individual": "TIDAL Individual",
    "disney:premium": "Disney+ Premium (no ads)",
    "hbomax:lowest_monthly": "HBO Max, cheapest monthly plan",
    "paramount:lowest_monthly": "Paramount+, cheapest monthly plan",
    "youtubetv:base": "YouTube TV base plan (US only)",
    "hulu:live_tv_with_ads": "Hulu + Live TV with ads (US only)",
    "peacock:premium": "Peacock Premium (with ads, US only)",
    "crunchyroll:fan": "Crunchyroll Fan (monthly)",
}

src = sqlite3.connect("data/streamflation.sqlite")
LIVE_DATE = live_date(src)
FX_DATE = fx_date(LIVE_DATE)
# Base for the "12-month change": last observation in the second half of the previous calendar year.
BASE_FROM, BASE_TO = f"{int(LIVE_DATE[:4]) - 1}-07-01", f"{int(LIVE_DATE[:4]) - 1}-12-31"
prices = pd.read_sql("SELECT * FROM prices", src)
# Archived pages often show a time-limited promo. Flag (never drop or change) archived prices that are under 80% of
# the median for the same plan and country; flagged rows are not used as the base of any price-change figure.
_med = prices.groupby(["plan_id", "iso2", "currency"])["amount_local"].transform("median")
prices["suspect_promo"] = ((prices.source == "wayback") & (prices.amount_local < 0.8 * _med)).astype(int)
countries = pd.read_sql("SELECT * FROM countries", src)
fx = pd.read_sql("SELECT currency, rate_to_usd FROM fx_rates WHERE date=?", src, params=(FX_DATE,))
ppp = pd.read_sql("SELECT iso2, year, factor FROM ppp", src)
cpi = pd.read_sql("SELECT iso2, period, value, source FROM cpi", src)
headline = pd.DataFrame({"plan_id": list(HEADLINE), "plan_title": list(HEADLINE.values())})
mintax = pd.DataFrame({"iso2": list(MIN_TAX_RATE), "min_tax": list(MIN_TAX_RATE.values())})

con = duckdb.connect()
for name, df in dict(prices=prices, countries=countries, fx=fx, ppp=ppp, cpi=cpi, headline=headline, mintax=mintax).items():
    con.register(name, df)

# Latest PPP year per country
con.execute("""CREATE VIEW ppp_latest AS SELECT iso2, arg_max(factor, year) AS ppp_factor, max(year) AS ppp_year
               FROM ppp GROUP BY iso2""")

# ---------------------------------------------------------------- league table (live)
league = con.execute(f"""
WITH live AS (
  SELECT p.*, h.plan_title FROM prices p JOIN headline h USING (plan_id)
  WHERE p.source='live' AND p.observed_date='{LIVE_DATE}'
)
SELECT l.plan_id, l.plan_title, l.iso2, c.name AS country, c.region, c.income_group,
       l.amount_local, l.currency, l.tax_included,
       round(l.amount_local / f.rate_to_usd, 2) AS usd,
       CASE WHEN l.tax_included IN ('no_stated','no_custom') AND m.min_tax IS NOT NULL
            THEN round(l.amount_local * (1 + m.min_tax) / f.rate_to_usd, 2) END AS usd_incl_min_tax_est,
       round(l.amount_local / pl.ppp_factor, 2) AS ppp_intl_dollars, pl.ppp_year,
       l.parse_confidence, l.source_url, l.raw_path
FROM live l
JOIN countries c ON c.iso2 = l.iso2
JOIN fx f ON f.currency = l.currency
LEFT JOIN ppp_latest pl ON pl.iso2 = l.iso2
LEFT JOIN mintax m ON m.iso2 = l.iso2
""").df()
league["rank_usd_cheapest"] = league.groupby("plan_id")["usd"].rank(method="min").astype(int)
league["n_countries"] = league.groupby("plan_id")["usd"].transform("count")
us = league[league.iso2 == "us"].set_index("plan_id")["usd"]
league["index_vs_us"] = (league["usd"] / league["plan_id"].map(us)).round(2)
league = league.sort_values(["plan_id", "usd"])
league.to_csv(f"{OUT}/league_table.csv", index=False)

spread = (league.groupby(["plan_id", "plan_title"])
          .agg(n_countries=("usd", "count"), min_usd=("usd", "min"), max_usd=("usd", "max"),
               cheapest=("country", lambda s: s.loc[league.loc[s.index, "usd"].idxmin()]),
               priciest=("country", lambda s: s.loc[league.loc[s.index, "usd"].idxmax()]),
               min_ppp=("ppp_intl_dollars", "min"), max_ppp=("ppp_intl_dollars", "max"))
          .reset_index())
spread["spread_usd_x"] = (spread.max_usd / spread.min_usd).round(2)
spread["spread_ppp_x"] = (spread.max_ppp / spread.min_ppp).round(2)
spread.to_csv(f"{OUT}/spread_by_plan.csv", index=False)

# ---------------------------------------------------------------- history (all observations, local currency)
hist = con.execute("""
SELECT p.plan_id, h.plan_title, p.iso2, c.name AS country, p.observed_date, p.source, p.amount_local, p.currency,
       p.tax_included, p.suspect_promo, p.parse_confidence, p.snapshot_timestamp, p.source_url, p.raw_path
FROM prices p JOIN countries c USING (iso2) LEFT JOIN headline h USING (plan_id)
ORDER BY p.plan_id, p.iso2, p.observed_date
""").df()
hist.to_csv(f"{OUT}/price_history.csv", index=False)

# ---------------------------------------------------------------- rises vs inflation
# 12-month change: latest observation in [BASE_FROM, BASE_TO] vs the live crawl.
# Only when both observations exist and use the same currency. CPI = latest World Bank annual figure
# (labelled with its year; calendar-2026 CPI does not exist yet).
rises = con.execute(f"""
WITH base AS (
  SELECT plan_id, iso2, arg_max(amount_local, observed_date) AS base_amount, max(observed_date) AS base_date,
         arg_max(currency, observed_date) AS base_cur
  FROM prices WHERE observed_date BETWEEN '{BASE_FROM}' AND '{BASE_TO}' AND suspect_promo = 0 GROUP BY plan_id, iso2
), now AS (
  SELECT plan_id, iso2, amount_local AS now_amount, currency AS now_cur FROM prices
  WHERE source='live' AND observed_date='{LIVE_DATE}'
), start AS (
  SELECT plan_id, iso2, arg_min(amount_local, observed_date) AS first_amount, min(observed_date) AS first_date,
         arg_min(currency, observed_date) AS first_cur
  FROM prices WHERE observed_date >= '2023-01-01' AND suspect_promo = 0 GROUP BY plan_id, iso2
), cpi_latest AS (
  SELECT iso2, arg_max(value, period) AS cpi_pct, max(period) AS cpi_year FROM cpi
  WHERE source LIKE 'World Bank%' GROUP BY iso2
), cpi_cum AS (
  SELECT iso2, round((exp(sum(ln(1 + value / 100))) - 1) * 100, 1) AS cpi_cum_2023_latest,
         string_agg(period, ',' ORDER BY period) AS cpi_years
  FROM cpi WHERE source LIKE 'World Bank%' AND period >= '2023' GROUP BY iso2
)
SELECT n.plan_id, h.plan_title, n.iso2, c.name AS country,
       b.base_date, b.base_amount, n.now_amount, n.now_cur AS currency,
       round((n.now_amount / b.base_amount - 1) * 100, 1) AS rise_12m_pct,
       cl.cpi_pct AS cpi_latest_pct, cl.cpi_year,
       round((n.now_amount / b.base_amount - 1) * 100 - cl.cpi_pct, 1) AS rise_minus_cpi_pts,
       s.first_date, s.first_amount,
       round((n.now_amount / s.first_amount - 1) * 100, 1) AS rise_since_first_pct,
       cc.cpi_cum_2023_latest, cc.cpi_years
FROM now n
JOIN headline h USING (plan_id)
JOIN countries c ON c.iso2 = n.iso2
LEFT JOIN base b ON b.plan_id = n.plan_id AND b.iso2 = n.iso2 AND b.base_cur = n.now_cur
LEFT JOIN start s ON s.plan_id = n.plan_id AND s.iso2 = n.iso2 AND s.first_cur = n.now_cur AND s.first_date < '{LIVE_DATE}'
LEFT JOIN cpi_latest cl ON cl.iso2 = n.iso2
LEFT JOIN cpi_cum cc ON cc.iso2 = n.iso2
WHERE b.base_amount IS NOT NULL OR s.first_amount IS NOT NULL
ORDER BY n.plan_id, rise_12m_pct DESC NULLS LAST
""").df()
# Not like-for-like: the plan lineup changed between the two observations, so no change is claimed.
NOT_COMPARABLE = {("spotify:individual", "in"): "Spotify India lineup changed (Lite 139 / Standard 199 / Platinum 299 in "
                  "Dec 2025; Lite dropped and Standard 139 by Jun 2026); not like-for-like"}
rises["note"] = [NOT_COMPARABLE.get((p, c), "") for p, c in zip(rises.plan_id, rises.iso2)]
for col in ["rise_12m_pct", "rise_minus_cpi_pts", "rise_since_first_pct"]:
    rises.loc[rises.note != "", col] = None
rises.to_csv(f"{OUT}/rises_vs_inflation.csv", index=False)

# ---------------------------------------------------------------- coverage matrix + not-shown list
cov = league.pivot_table(index="plan_title", columns="iso2", values="usd", aggfunc="first")
cov.to_csv(f"{OUT}/coverage_matrix_usd.csv")
ns = pd.read_sql("SELECT * FROM not_shown WHERE source='live'", src)
ns.to_csv(f"{OUT}/not_shown_live.csv", index=False)

print(f"league rows={len(league)} plans={league.plan_id.nunique()} countries={league.iso2.nunique()}")
print(f"history rows={len(hist)} (wayback={int((hist.source == 'wayback').sum())})")
print(f"rises rows={len(rises)} with 12m base={int(rises.rise_12m_pct.notna().sum())}")
print(spread[["plan_title", "n_countries", "min_usd", "cheapest", "max_usd", "priciest", "spread_usd_x", "spread_ppp_x"]]
      .to_string(index=False))
