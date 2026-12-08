# Quality report

## 1. Re-fetch 10 random live prices (fresh ScrapeOps request)

| plan | country | stored | re-fetched | result |
|---|---|---|---|---|
| spotify:student | ch | 8.95 CHF | 8.95 | match |
| netflix:premium | ca | 23.99 CAD | 23.99 | match |
| crunchyroll:fan | br | 19.90 BRL | 19.90 | match |
| netflix:standard | co | 32,900.00 COP | 32,900.00 | match |
| hbomax:lowest_monthly | co | 18,900.00 COP | 18,900.00 | match |
| netflix:standard_ads | fr | 7.99 EUR | 7.99 | match |
| applemusic:individual | pl | 26.99 PLN | 26.99 | match |
| tidal:individual | es | 11.99 EUR | 11.99 | match |
| ytpremium:premium_lite | nz | 13.99 NZD | 13.99 | match |
| netflix:mobile | th | 99.00 THB | 99.00 | match |

**10/10 matched.** A 'geo/parse miss' means the proxy exit served another country's page this time; the stored value is not affected.

## 2. Re-parse 10 random saved raw pages

| plan | country | stored | re-parsed | result |
|---|---|---|---|---|
| deezer:family | br | 39.90 BRL | 39.9 | match |
| netflix:premium | pl | 75.00 PLN | 75.0 | match |
| applemusic:student | se | 69.00 SEK | 69.0 | match |
| ytpremium:student | hu | 1,690.00 HUF | 1690.0 | match |
| ytpremium:individual | us | 15.99 USD | 15.99 | match |
| spotify:individual | kr | 11,990.00 KRW | 11990.0 | match |
| applemusic:individual | co | 18,500.00 COP | 18500.0 | match |
| netflix:premium | br | 71.90 BRL | 71.9 | match |
| paramount:lowest_monthly | co | 23,500.00 COP | 23500.0 | match |
| spotify:family | hu | 3,690.00 HUF | 3690.0 | match |

**10/10 matched.**

## 3. Currency = local currency on every live row

538/538 rows OK.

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
| disney | ar | no_premium_monthly_price_in_html (JS-rendered or plan absent) |
| disney | au | no_premium_monthly_price_in_html (JS-rendered or plan absent) |
| disney | cl | no_premium_monthly_price_in_html (JS-rendered or plan absent) |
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
| tidal | au | ambiguous_dollar_sign: bare $ without a local marker |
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