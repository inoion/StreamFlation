"""Services, countries and URL builders. Country codes are ISO2 lower-case."""

# Countries verified on 2026-12-05 to exit from the right country via ScrapeOps
# (ipinfo.io check). TR, NG, ZA, EG, AE, SA, PH, KE, PK, VN, MY, UA, CZ, TW, HK,
# PE, MA, RU fell back to another country and are excluded.
COUNTRIES = {
    # iso2: (name, currency, region, income_group[World Bank FY26])
    "us": ("United States", "USD", "North America", "High"),
    "ca": ("Canada", "CAD", "North America", "High"),
    "mx": ("Mexico", "MXN", "Latin America", "Upper-middle"),
    "br": ("Brazil", "BRL", "Latin America", "Upper-middle"),
    "ar": ("Argentina", "ARS", "Latin America", "Upper-middle"),
    "cl": ("Chile", "CLP", "Latin America", "High"),
    "co": ("Colombia", "COP", "Latin America", "Upper-middle"),
    "gb": ("United Kingdom", "GBP", "Europe", "High"),
    "de": ("Germany", "EUR", "Europe", "High"),
    "fr": ("France", "EUR", "Europe", "High"),
    "es": ("Spain", "EUR", "Europe", "High"),
    "it": ("Italy", "EUR", "Europe", "High"),
    "nl": ("Netherlands", "EUR", "Europe", "High"),
    "pl": ("Poland", "PLN", "Europe", "High"),
    "se": ("Sweden", "SEK", "Europe", "High"),
    "ch": ("Switzerland", "CHF", "Europe", "High"),
    "ro": ("Romania", "RON", "Europe", "High"),
    "hu": ("Hungary", "HUF", "Europe", "High"),
    "in": ("India", "INR", "Asia", "Lower-middle"),
    "jp": ("Japan", "JPY", "Asia", "High"),
    "kr": ("South Korea", "KRW", "Asia", "High"),
    "id": ("Indonesia", "IDR", "Asia", "Upper-middle"),
    "sg": ("Singapore", "SGD", "Asia", "High"),
    "th": ("Thailand", "THB", "Asia", "Upper-middle"),
    "il": ("Israel", "ILS", "Middle East", "High"),
    "au": ("Australia", "AUD", "Oceania", "High"),
    "nz": ("New Zealand", "NZD", "Oceania", "High"),
}

APPLE_PATH = {"us": "", "gb": "uk/", "ch": "chde/"}
SPOTIFY_PATH = {"gb": "uk"}
HBO_LANG = {"br": "pt", "pl": "pl", "mx": "es", "ar": "es", "cl": "es", "co": "es", "es": "es",
            "fr": "fr", "de": "de", "it": "it", "nl": "nl", "se": "sv", "ro": "ro", "hu": "hu",
            "id": "en", "th": "en", "jp": "ja", "kr": "ko", "ch": "de"}


DISNEY_LOCALE = {"us": "en-us", "ca": "en-ca", "mx": "es-mx", "br": "pt-br", "ar": "es-ar", "cl": "es-cl",
                 "co": "es-co", "gb": "en-gb", "de": "de-de", "fr": "fr-fr", "es": "es-es", "it": "it-it",
                 "nl": "nl-nl", "pl": "pl-pl", "se": "sv-se", "ch": "de-ch", "ro": "ro-ro", "hu": "hu-hu",
                 "jp": "ja-jp", "kr": "ko-kr", "id": "id-id", "sg": "en-sg", "th": "th-th", "il": "he-il",
                 "au": "en-au", "nz": "en-nz"}


def _apple(c, product):
    return f"https://www.apple.com/{APPLE_PATH.get(c, c + '/')}{product}/"


# service_id: (name, category, url_builder(country) -> url or None if not sold, notes)
SERVICES = {
    "netflix": ("Netflix", "video",
                lambda c: "https://help.netflix.com/en/node/24926",
                "Help-centre 'Plans and Pricing' page; country chosen by IP."),
    "spotify": ("Spotify", "music",
                lambda c: f"https://www.spotify.com/{SPOTIFY_PATH.get(c, c)}/premium/",
                "Per-country path; prices from embedded Next.js plan data."),
    "ytpremium": ("YouTube Premium", "music",
                  lambda c: f"https://www.youtube.com/premium?gl={c.upper()}&hl=en",
                  "Country by IP plus YouTube's own gl parameter; prices from ytInitialData."),
    "disney": ("Disney+", "video",
               lambda c: f"https://www.disneyplus.com/{DISNEY_LOCALE[c]}" if c in DISNEY_LOCALE else None,
               "Per-country locale path. India is JioHotstar (excluded)."),
    "appletv": ("Apple TV", "video", lambda c: _apple(c, "apple-tv"), "Per-country path."),
    "applemusic": ("Apple Music", "music", lambda c: _apple(c, "apple-music"), "Per-country path."),
    "deezer": ("Deezer", "music", lambda c: "https://www.deezer.com/en/offers", "Country by IP."),
    "tidal": ("TIDAL", "music", lambda c: "https://tidal.com/pricing", "Country by IP."),
    "hbomax": ("HBO Max", "video",
               lambda c: f"https://www.hbomax.com/{c}/{HBO_LANG.get(c, 'en')}",
               "Per-country path."),
    "paramount": ("Paramount+", "video",
                  lambda c: "https://www.paramountplus.com/" + ("" if c == "us" else f"{c}/"),
                  "Per-country path; many countries not served."),
    "primevideo": ("Prime Video", "video",
                   lambda c: "https://www.primevideo.com/offers/nonprimehomepage",
                   "Country by IP. Often bundled with Amazon Prime; price shown only in some countries."),
    "youtubetv": ("YouTube TV", "live-tv",
                  lambda c: "https://tv.youtube.com/welcome/" if c == "us" else None,
                  "US only. US anchor."),
    "peacock": ("Peacock", "video",
                lambda c: "https://www.peacocktv.com/help/article/how-much-does-a-peacock-subscription-cost"
                if c == "us" else None,
                "US only. Official help article (the plan picker is JavaScript-only)."),
    "crunchyroll": ("Crunchyroll", "video",
                    lambda c: "https://www.crunchyroll.com/premium",
                    "Country by IP. Plan cards are rendered by JavaScript: needs ScrapeOps render_js (paid)."),
    "hulu": ("Hulu", "video",
             lambda c: "https://www.hulu.com/welcome" if c == "us" else None,
             "US only."),
}


# Paid ScrapeOps options, used only where basic requests cannot show the price (approved by the project owner).
# Measured cost on 2026-12-05: render_js+wait ~11-17 credits/page, residential ~12 credits/page (basic = 1).
PAID_EXTRA = {"crunchyroll": {"render_js": "true", "wait": "8000"}}
YT_RESIDENTIAL = {"residential": "true"}


# ---------------------------------------------------------------- run dates
def live_date(db=None) -> str:
    """Date of the live crawl: $LIVE_DATE if set, else the latest live observation in the DB, else today."""
    import os
    from datetime import date
    if os.environ.get("LIVE_DATE"):
        return os.environ["LIVE_DATE"]
    if db is not None:
        row = db.execute("SELECT max(observed_date) FROM prices WHERE source='live'").fetchone()
        if row and row[0]:
            return row[0]
    return date.today().isoformat()


def fx_date(live: str) -> str:
    """Last weekday before the live crawl (ECB publishes reference rates on business days)."""
    from datetime import date, timedelta
    d = date.fromisoformat(live) - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d.isoformat()
