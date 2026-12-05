# Draft headlines (every number is from data/outputs/*.csv)

Source files: league_table.csv, spread_by_plan.csv, rises_vs_inflation.csv. Live prices 5 Dec 2026, FX 4 Dec 2026,
CPI = World Bank latest year (2025 for most countries; Argentina 2024).

## Blog / press
"YouTube TV's base plan is now $89.99. We priced 14 streaming services in 27 countries: of 77 plan-country prices we
could track over the last year, 41 went up, and 41 rose faster than local inflation."
- Median 12-month change: +6.7%. Median latest inflation in the same countries: 2.8%.
- Peacock Premium (US): $10.99 (Aug 2025) to $12.99 (+18.2%); $5.99 in Nov 2023, so +116.9% since then.

## LinkedIn
"YouTube Premium Individual costs $20.96 a month in Switzerland and $1.60 in India: 13.1 times more. We checked 27 countries."
- Spotify Premium Individual: $18.68 (Switzerland) vs $1.49 (India), 12.5x; 3.0x after purchasing-power adjustment.
- Netflix Standard: $26.82 (Switzerland) vs $5.37 (India), 5.0x.

## Reddit r/cordcutters
"I tracked Spotify, Apple Music, Apple TV and Disney+ prices in 27 countries since 2023 using the Wayback Machine.
Apple Music Individual went up in 20 of 22 countries in the last 12 months (median +9.1%)."

## Press pitch subject
"Data: streaming prices rose 6.7% (median) in the last year, vs 2.8% inflation"
- Based on 77 plan-country pairs with two dated observations, across 6 services, not all 14. Say so in the pitch.

## Manual checks done on 2026-12-05
- Disney+ Mexico/Colombia/Argentina/Chile "+53% to +127%" rises were WRONG and are removed. The archived base had been
  read from a promo banner, a discount notice or the cheaper ad tier. Parser fixed; corrected changes:
  Mexico MXN 319 -> 339 (+6.3%), Colombia COP 49,900 -> 54,900 (+10.0%).
  Argentina and Chile live pages show only a "from" price tied to a 6-month discount, so no regular monthly price
  is recorded for 5 Dec 2026 (not shown, no change claimed).
- Spotify India -30% is NOT a price cut: the plan lineup changed (Lite/Standard/Platinum at INR 139/199/299 in Dec 2025;
  Lite dropped and Standard at INR 139 by Jun 2026). Excluded from all change figures.
- Spotify Indonesia -25% (Premium Standard IDR 79,900 -> 59,900): same plan label in all 6 observations since Dec 2025,
  supported by 4 dated observations from Jun 2026 on. Kept as a real price cut.
- 129 archived prices (of 3,252 history rows) are under 80% of the usual price for that plan and country, which is
  typical of promos. They are flagged `suspect_promo=1` in price_history.csv and never used as the base of a change.

- Disney+ US $21.49: confirmed. The saved page says "Disney+ Premium in the United States ... $21.49/month or
  $214.99/year".
- TIDAL Australia $6.99: REMOVED. The page shows a bare "$" with no "A$", and an Italy-routed fetch got the same
  "$6.99", so the currency is not certain. Now listed in not_shown_live.csv as "ambiguous_dollar_sign".

## Still to check
- Disney+ Canada $16.99: matches 6 archived pages since Dec 2025. Low risk.
- Netflix 12-month change exists for the US only (1 row).
