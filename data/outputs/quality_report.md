# Quality report

## 1. Re-fetch 10 random live prices (fresh ScrapeOps request)

| plan | country | stored | re-fetched | result |
|---|---|---|---|---|
| deezer:student | cl | 2,300.00 CLP | 2,300.00 | match |
| netflix:standard | kr | 13,500.00 KRW | 13,500.00 | match |
| netflix:premium | br | 71.90 BRL | 71.90 | match |
| netflix:standard | il | 54.90 ILS | 54.90 | match |
| crunchyroll:fan | nl | 7.99 EUR | 7.99 | match (re-checked with render_js; the first re-fetch was sent without it, a bug in this check, now fixed) |
| netflix:premium | nz | 33.99 NZD | 33.99 | match |
| ytpremium:family | ch | 33.90 CHF | 33.90 | match |
| ytpremium:family | cl | 11,000.00 CLP | 11,000.00 | match |
| appletv:monthly | fr | 9.99 EUR | 9.99 | match |
| spotify:family | fr | 21.24 EUR | 21.24 | match |

**10/10 matched** (after the re-check above). A 'geo/parse miss' means the proxy exit served another country's page this time; the stored value is not affected.

## 2. Re-parse 10 random saved raw pages

| plan | country | stored | re-parsed | result |
|---|---|---|---|---|
| crunchyroll:mega_fan | th | 119.00 THB | 119.0 | match |
| disney:premium | ca | 16.99 CAD | 16.99 | match |
| spotify:student | br | 12.90 BRL | 12.9 | match |
| ytpremium:premium_lite | ch | 10.90 CHF | 10.9 | match |
| applemusic:individual | se | 119.00 SEK | 119.0 | match |
| deezer:family | ch | 22.95 CHF | 22.95 | match |
| deezer:family | es | 19.99 EUR | 19.99 | match |
| ytpremium:individual | es | 15.99 EUR | 15.99 | match |
| netflix:basic | sg | 15.98 SGD | 15.98 | match |
| crunchyroll:fan_annual | in | 469.00 INR | 469.0 | match |

**10/10 matched.**

## 3. Currency = local currency on every live row

542/542 rows OK.

## 4. Dropped service x country pairs (live)

| service | country | reason |
|---|---|---|
| applemusic | ar | fetch_failed_or_not_fetched |
| applemusic | br | fewer_than_2_plan_prices |
| applemusic | il | not_apple_music_page |
| applemusic | jp | fewer_than_2_plan_prices |
| applemusic | ro | geo_mismatch: US page served |
| appletv | ar | fetch_failed_or_not_fetched |
| appletv | au | no_price_near_trial_text |
| appletv | br | no_price_near_trial_text |
| appletv | es | no_price_near_trial_text |
| appletv | il | fetch_failed_or_not_fetched |
| appletv | in | no_price_near_trial_text |
| appletv | nz | no_price_near_trial_text |
| appletv | ro | not_apple_tv_page |
| appletv | se | no_price_near_trial_text |
| appletv | sg | no_price_near_trial_text |
| crunchyroll | co | no_local_currency_price |
| crunchyroll | il | no_local_currency_price |
| crunchyroll | jp | plan_cards_not_rendered |
| crunchyroll | kr | no_local_currency_price |
| crunchyroll | nz | no_local_currency_price |
| deezer | ca | geo_mismatch: identical to US dollar prices |
| deezer | id | no_local_currency_price |
| deezer | il | no_local_currency_price |
| deezer | in | not_available_in_country |
| deezer | kr | not_available_in_country |
| deezer | nz | no_local_currency_price |
| deezer | ro | no_local_currency_price |
| deezer | th | no_local_currency_price |
| disney | au | no_premium_monthly_price_in_html (JS-rendered or plan absent) |
| disney | es | no_premium_monthly_price_in_html (JS-rendered or plan absent) |
| disney | hu | no_premium_monthly_price_in_html (JS-rendered or plan absent) |
| disney | il | no_premium_monthly_price_in_html (JS-rendered or plan absent) |
| disney | it | no_premium_monthly_price_in_html (JS-rendered or plan absent) |
| disney | jp | no_premium_monthly_price_in_html (JS-rendered or plan absent) |
| hbomax | au | no_from_price_found |
| hbomax | ca | fetch_failed_or_not_fetched |
| hbomax | ch | no_from_price_found |
| hbomax | gb | no_from_price_found |
| hbomax | hu | no_from_price_found |
| hbomax | id | no_from_price_found |
| hbomax | il | no_from_price_found |
| hbomax | in | not_available_in_country |
| hbomax | jp | not_available_in_country |
| hbomax | kr | fetch_failed_or_not_fetched |
| hbomax | nl | no_from_price_found |
| hbomax | nz | no_from_price_found |
| hbomax | ro | no_from_price_found |
| hbomax | se | no_from_price_found |
| hbomax | sg | no_from_price_found |
| hbomax | th | no_from_price_found |
| hbomax | us | no_from_price_found |
| netflix | ro | geo_mismatch: page currency 'Euro' |
| paramount | es | not_available_in_country (generic page) |
| paramount | gb | no_from_price_found |
| paramount | hu | not_available_in_country (generic page) |
| paramount | id | not_available_in_country (generic page) |
| paramount | il | not_available_in_country (generic page) |
| paramount | in | not_available_in_country (generic page) |
| paramount | jp | no_from_price_found |
| paramount | kr | not_available_in_country (generic page) |
| paramount | nl | not_available_in_country (generic page) |
| paramount | nz | not_available_in_country (generic page) |
| paramount | pl | not_available_in_country (generic page) |
| paramount | ro | not_available_in_country (generic page) |
| paramount | se | not_available_in_country (generic page) |
| paramount | sg | not_available_in_country (generic page) |
| paramount | th | not_available_in_country (generic page) |
| spotify | il | no_local_currency_plan |
| spotify | sg | no_local_currency_plan |
| tidal | ar | fetch_failed_or_not_fetched |
| tidal | ca | no_local_currency_price |
| tidal | ch | fetch_failed_or_not_fetched |
| tidal | cl | fetch_failed_or_not_fetched |
| tidal | co | fetch_failed_or_not_fetched |
| tidal | hu | fetch_failed_or_not_fetched |
| tidal | id | fetch_failed_or_not_fetched |
| tidal | il | fetch_failed_or_not_fetched |
| tidal | in | no_local_currency_price |
| tidal | jp | no_local_currency_price |
| tidal | kr | fetch_failed_or_not_fetched |
| tidal | mx | fetch_failed_or_not_fetched |
| tidal | nl | fetch_failed_or_not_fetched |
| tidal | nz | fetch_failed_or_not_fetched |
| tidal | ro | fetch_failed_or_not_fetched |
| tidal | se | fetch_failed_or_not_fetched |
| tidal | sg | fetch_failed_or_not_fetched |
| tidal | th | fetch_failed_or_not_fetched |

Not attempted (service not sold there by design, e.g. US-only): 79 pairs.
Prime Video was excluded entirely: it is bundled with Amazon Prime and shows a standalone price in only a few countries.