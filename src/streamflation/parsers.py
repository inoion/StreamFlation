"""Per-service parsers. Each returns (rows, reason):
rows = list of dict(plan_key, plan_label_raw, amount, currency, has_ads, billing, promo, confidence, context)
reason = None if rows were found, else a short not_shown reason.

Rules: never guess. A price is only returned when it is in the page's local currency
(see CURRENCY_TOKENS) and attached to an identifiable plan.
"""
from __future__ import annotations

import json
import re

from bs4 import BeautifulSoup

from .config import COUNTRIES

ZERO_DEC = {"JPY", "KRW", "CLP", "COP", "IDR", "HUF"}  # treated as whole-unit currencies

# Tokens that identify each country's local currency on a page. "$" alone is accepted only
# for dollar/peso countries, and then the parse is cross-checked against the US page.
CURRENCY_TOKENS = {
    "USD": [r"US\$", r"USD", r"\$"], "CAD": [r"CA\$", r"CAD", r"\$"], "MXN": [r"MX\$", r"MXN", r"\$"],
    "BRL": [r"R\$", r"BRL"], "ARS": [r"ARS", r"\$"], "CLP": [r"CLP", r"\$"], "COP": [r"COP", r"\$"],
    "GBP": [r"£", r"GBP"], "EUR": [r"€", r"EUR"], "PLN": [r"zł", r"PLN"], "SEK": [r"kr", r"SEK"],
    "CHF": [r"CHF"], "RON": [r"lei", r"RON"], "HUF": [r"Ft", r"HUF"], "INR": [r"₹", r"Rs\.?", r"INR"],
    "JPY": [r"円", r"¥", r"￥", r"JPY"], "KRW": [r"원", r"₩", r"KRW"], "IDR": [r"Rp", r"IDR"],
    "SGD": [r"S\$", r"SGD"], "THB": [r"฿", r"บาท", r"THB"], "ILS": [r"₪", r"ILS", r"NIS"],
    "AUD": [r"A\$", r"AU\$", r"AUD", r"\$"], "NZD": [r"NZ\$", r"NZD", r"\$"],
}
FOREIGN_MARKERS = [r"US\$", r"USD", r"€", r"£", r"R\$", r"A\$", r"NZ\$", r"S\$", r"CA\$", r"MX\$", r"₹", r"円", r"₩"]
NUM = r"\d{1,3}(?:[.,\s  ]\d{3})*(?:[.,]\d{1,2})?|\d+(?:[.,]\d{1,2})?"


def currency_of(cc: str) -> str:
    return COUNTRIES[cc][1]


def price_regex(cur: str) -> re.Pattern:
    toks = "|".join(CURRENCY_TOKENS[cur])
    return re.compile(rf"(?:(?P<pre>{toks})\s?(?P<n1>{NUM}))|(?:(?P<n2>{NUM})\s?(?P<post>{toks}))")


def parse_amount(s: str, cur: str) -> float | None:
    s = s.replace(" ", " ").replace(" ", " ").strip()
    s = re.sub(r"\s(?=\d{3}\b)", "", s)  # "1 990" -> "1990"
    if "," in s and "." in s:
        dec = "," if s.rfind(",") > s.rfind(".") else "."
        s = s.replace("." if dec == "," else ",", "").replace(dec, ".")
    elif "," in s or "." in s:
        sep = "," if "," in s else "."
        tail = s.split(sep)[-1]
        if len(tail) == 3 or (cur in ZERO_DEC and len(tail) == 3):
            s = s.replace(sep, "")
        elif len(tail) in (1, 2) and s.count(sep) == 1:
            s = s.replace(sep, ".")
        else:
            s = s.replace(sep, "")
    try:
        v = float(s)
    except ValueError:
        return None
    return v if v > 0 else None


def find_prices(text: str, cc: str):
    """Yield (start, end, amount, raw) for local-currency prices in text."""
    cur = currency_of(cc)
    rx = price_regex(cur)
    for m in rx.finditer(text):
        raw = m.group(0)
        pre = text[max(0, m.start() - 3):m.start()]
        # Reject "$" matches that are really US$/A$/R$ etc. for a different currency.
        tok = m.group("pre") or m.group("post") or ""
        if tok == "$" and re.search(r"(US|A|AU|NZ|S|R|CA|MX|C)$", pre):
            if not (cur == "USD" and pre.endswith("US")):
                continue
        n = m.group("n1") or m.group("n2")
        v = parse_amount(n, cur)
        if v is not None:
            yield m.start(), m.end(), v, raw


def soup_text(html: str) -> str:
    return BeautifulSoup(html, "lxml").get_text(" | ", strip=True)


def ctx(text, i, j, w=90):
    return text[max(0, i - w):j + w].replace("\n", " ")


def _row(plan_key, label, amount, cc, ads=None, billing="monthly", promo=0, conf=0.9, context=""):
    return dict(plan_key=plan_key, plan_label_raw=label, amount=amount, currency=currency_of(cc),
                has_ads=ads, billing=billing, promo=promo, confidence=conf, context=context[:400])


# --------------------------------------------------------------------------- Netflix
NETFLIX_CUR = {"USD": "US Dollar", "CAD": "Canadian Dollar", "MXN": "Mexican Peso", "BRL": "Brazilian Real",
               "ARS": "Argentine Peso", "CLP": "Chilean Peso", "COP": "Colombian Peso", "GBP": "British Pound",
               "EUR": "Euro", "PLN": "Polish Zloty", "SEK": "Swedish Krona", "CHF": "Swiss Franc",
               "RON": "Romanian Leu", "HUF": "Hungarian Forint", "INR": "Indian Rupee", "JPY": "Japanese Yen",
               "KRW": "Korean Won", "IDR": "Indonesian Rupiah", "SGD": "Singapore Dollar", "THB": "Thai Baht",
               "ILS": "Israeli", "AUD": "Australian Dollar", "NZD": "New Zealand Dollar"}
NETFLIX_PLANS = [("Standard with ads", "standard_ads", 1), ("Basic with ads", "basic_ads", 1), ("Mobile", "mobile", 0),
                 ("Basic", "basic", 0), ("Standard", "standard", 0), ("Premium", "premium", 0)]


def netflix(html, cc):
    t = soup_text(html)
    m = re.search(r"Pricing \(([^)]+)\)", t)
    if not m:
        return [], "no_pricing_section"
    want = NETFLIX_CUR[currency_of(cc)]
    if want.lower() not in m.group(1).lower():
        return [], f"geo_mismatch: page currency '{m.group(1)}'"
    sec = t[m.end():m.end() + 1500]
    rows = []
    for label, key, ads in NETFLIX_PLANS:
        mm = re.search(rf"\|\s*{re.escape(label)}\s*\|\s*\*?\s*:\s*([^|]+?)\s*/\s*month", sec)
        if mm:
            ps = list(find_prices(mm.group(1), cc))
            if len(ps) == 1:
                rows.append(_row(key, label, ps[0][2], cc, ads=ads, conf=0.95, context=mm.group(0)))
    return rows, (None if rows else "plans_not_parsed")


# --------------------------------------------------------------------------- Spotify
def _next_data(html):
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
    return json.loads(m.group(1)) if m else None


def _walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from _walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from _walk(v)


SPOTIFY_KEY = {"PREMIUM_INDIVIDUAL": "individual", "PREMIUM_STANDARD": "individual", "PREMIUM_DUO": "duo",
               "PREMIUM_FAMILY": "family", "PREMIUM_STUDENT": "student", "PREMIUM_STANDARD_STUDENT": "student",
               "PLATINUM": "platinum", "PREMIUM_LITE": "lite", "LITE": "lite"}


def spotify(html, cc):
    d = _next_data(html)
    if not d:
        return [], "no_next_data"
    rows, seen = [], set()
    for o in _walk(d):
        if not (isinstance(o.get("planId"), str) and "header" in o and "primaryPriceDescription" in o):
            continue
        key = SPOTIFY_KEY.get(o["planId"], o["planId"].lower())
        if key in seen:
            continue
        # Regular (post-intro) monthly price: secondary description if present, else primary.
        promo = bool(o.get("secondaryPriceDescription"))
        src = o.get("secondaryPriceDescription") or o.get("primaryPriceDescription") or ""
        ps = list(find_prices(src, cc))
        if not ps:
            continue
        seen.add(key)
        rows.append(_row(key, o["header"], ps[0][2], cc, ads=0, conf=0.95,
                         context=f"{o['planId']}: {src} | intro_offer={promo}"))
    if not rows:
        return spotify_text(html, cc)
    return rows, None


def spotify_text(html, cc):
    """Fallback for older (archived) Spotify layouts without plan JSON."""
    t = soup_text(html)
    rows = []
    for key, labels in [("individual", [r"Premium Individual", r"\|\s*Individual\s*\|"]),
                        ("duo", [r"Premium Duo\s*\|", r"\|\s*Duo\s*\|"]),
                        ("family", [r"Premium Family\s*\|", r"\|\s*Family\s*\|"]),
                        ("student", [r"Premium Student\s*\|", r"\|\s*Student\s*\|"])]:
        v, c = label_price(t, cc, labels, window=220, stop=r"Premium (?:Individual|Duo|Family|Student)")
        if v:
            rows.append(_row(key, f"{key} (text layout)", v, cc, ads=0, conf=0.75, context=c))
    return rows, (None if rows else "no_local_currency_plan")


# --------------------------------------------------------------------------- YouTube Premium
def ytpremium(html, cc):
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", html, re.S)
    if not m:
        return [], "no_ytInitialData"
    d = json.loads(m.group(1))
    rows, seen = [], set()
    for o in _walk(d):
        card = o.get("lpOfferCardViewModel") if isinstance(o, dict) else None
        if not card:
            continue
        title = (card.get("title") or {}).get("content", "")
        for opt in card.get("offerOptions", []):
            v = opt.get("lpOfferCardOptionViewModel", {})
            eyebrow = (v.get("eyebrowText") or {}).get("content", "")
            ptxt = (v.get("title") or {}).get("content", "")
            if "month" not in ptxt.lower():
                continue
            ps = list(find_prices(ptxt, cc))
            if not ps:
                continue
            key = re.sub(r"\W+", "_", title.lower()).strip("_")
            if key in seen:
                continue
            seen.add(key)
            starts_at = "starts at" in ptxt.lower()
            rows.append(_row(key, title, ps[0][2], cc, ads=1 if "lite" in key else 0,
                             conf=0.8 if starts_at else 0.95, context=f"{eyebrow}: {ptxt}"))
    return rows, (None if rows else "no_local_currency_offer")


# --------------------------------------------------------------------------- label-window helpers
def label_price(text, cc, labels, window=160, stop=None):
    """First local price within `window` chars after the first occurrence of any label."""
    for lab in labels:
        for m in re.finditer(lab, text):
            seg = text[m.end():m.end() + window]
            if stop:
                s = re.search(stop, seg)
                seg = seg[:s.start()] if s else seg
            ps = list(find_prices(seg, cc))
            if ps:
                i, j, v, raw = ps[0]
                return v, ctx(text, m.start(), m.end() + j, 40)
    return None, None


def deezer(html, cc):
    t = soup_text(html)
    if "coming soon" in t.lower() or "soon be available" in t.lower():
        return [], "not_available_in_country"
    rows = []
    for label, key in [("Premium", "premium"), ("Student", "student"), ("Duo", "duo"), ("Family", "family")]:
        v, c = label_price(t, cc, [rf"\|\s*{label}\s*\|"], window=120, stop=r"\|\s*(Premium|Student|Duo|Family)\s*\|")
        if v:
            rows.append(_row(key, label, v, cc, ads=0, conf=0.9, context=c))
    return rows, (None if rows else "no_local_currency_price")


def tidal(html, cc):
    t = soup_text(html)
    rows = []
    for label, key in [("Individual", "individual"), ("Family", "family")]:
        v, c = label_price(t, cc, [rf"\|\s*{label}\s*\|"], window=80)
        # A bare "$" outside the US is ambiguous (TIDAL serves "$6.99" to several regions, e.g. AU and an
        # Italy-routed fetch). Accept it only with a local marker such as A$, C$, NZ$, MX$.
        if v and cc != "us" and re.search(r"(?<![A-Z])\$\s?\d", c or "") and not re.search(r"[A-Z]{1,3}\$", c or ""):
            return [], "ambiguous_dollar_sign: bare $ without a local marker"
        if v:
            rows.append(_row(key, label, v, cc, ads=0, conf=0.9, context=c))
    return rows, (None if rows else "no_local_currency_price")


def applemusic(html, cc):
    t = soup_text(html)
    if "Apple Music - Apple" not in t[:200] and "Apple Music – Apple" not in t[:200]:
        return [], "not_apple_music_page"
    if cc != "us" and re.match(r"Apple Music [-–] Apple \|", t):
        return [], "geo_mismatch: US page served"
    # Plan cards: each price is immediately followed by a per-month marker. Apple One prices
    # (bundles) are written differently ("from X per month") and are excluded by the stop rule.
    ps = []
    for i, j, v, raw in find_prices(t, cc):
        after = t[j:j + 12]
        if not re.match(r"\s*(?:/|per |al |pro |par |a |miesięcznie|havonta|månad|\|)?\s*" + MONTH, after, re.I):
            continue
        if "Apple One" in t[max(0, i - 80):i]:
            break
        if v not in [p[2] for p in ps]:
            ps.append((i, j, v, raw))
        if len(ps) == 3:
            break
    if len(ps) < 2:
        return [], "fewer_than_2_plan_prices"
    keys = ["student", "individual", "family"] if len(ps) == 3 else ["individual", "family"]
    out = []
    for (i, j, v, raw), key in zip(sorted(ps, key=lambda p: p[2]), keys):
        out.append(_row(key, f"{key} (price rank among {len(ps)} plan cards)", v, cc, ads=0, conf=0.85,
                        context=ctx(t, i, j)))
    return out, None


TRIAL = re.compile(r"7[\s‑\-‑]*(?:-?day|days|días|dias|jours|giorni|dagen|dni|dagar|zile|napos|日間|일|hari|วัน|tägig|Tage)", re.I)


def appletv(html, cc):
    t = soup_text(html)
    if not re.match(r"Apple TV [-–] Apple", t):
        return [], "not_apple_tv_page"
    if cc != "us" and re.match(r"Apple TV [-–] Apple \|", t):
        return [], "geo_mismatch: US page served"
    for i, j, v, raw in find_prices(t, cc):
        if TRIAL.search(t[max(0, i - 220):i]) or TRIAL.search(t[j:j + 60]):
            return [_row("monthly", "Apple TV monthly (after 7-day trial)", v, cc, ads=0, conf=0.85, context=ctx(t, i, j, 160))], None
    return [], "no_price_near_trial_text"


# --------------------------------------------------------------------------- Disney+
MONTH = r"(?:/\s*|per\s|pro\s|al\s|par\s|a\s|på\s)?\s*(?:month|mo\b|mês|mes\b|Monat|mois|mese|maand|miesiąc|mies|månad|lună|luna|hó|月|월|bulan|เดือน|חודש)"
DISNEY_PREMIUM = [r"\bPremium\b",r"디즈니\+\s*프리미엄", r"プレミアム", r"พรีเมียม", r"פרימיום"]


DISNEY_PROMO_CTX = (r"Precio con descuento|Premium Anual|Ahorra(?:r|rá)? desde \d+ ?%|discounted price|Preço com desconto"
                    r"|SUSCRIB[IÍ]R(?:ME|TE) AHORA|sin impuestos")
DISNEY_PROMO_AFTER = r"durante (?:dos|tres|\d+) mes|for (?:the first )?(?:\d+|two|three) months|por \d+ mes|für \d+ Monat"


def disney(html, cc):
    t = BeautifulSoup(html, "lxml").get_text(" ", strip=True)
    if cc == "us":
        # US page leads with bundles; the standalone plans are in a text block.
        rows = []
        m = re.search(r"(\$\d+\.\d\d)/month or \$[\d.,]+/year Save over \d+%\**\s*on Disney\+ Premium", t)
        if m:
            v = list(find_prices(m.group(1), cc))[0][2]
            rows.append(_row("premium", "Disney+ Premium (No Ads)", v, cc, ads=0, conf=0.85, context=ctx(t, m.start(), m.end(), 30)))
        return rows, (None if rows else "no_standalone_price_found")
    rows = []
    for lab in DISNEY_PREMIUM:
        for m in re.finditer(lab, t):
            # Skip promo banners and discount legal text ("Premium Anual", "Precio con descuento", "Rabatt"...).
            if re.search(DISNEY_PROMO_CTX, t[max(0, m.start() - 120):m.end() + 40], re.I)                     or re.search(r"Precio con descuento|Preço com desconto|Oferta", t[max(0, m.start() - 400):m.start()]):
                continue
            seg = t[m.end():m.end() + 260]
            cands = [(i, j, v) for i, j, v, raw in find_prices(seg, cc) if re.match(MONTH, seg[j:j + 25].strip(" |"), re.I)
                     or re.search(MONTH, seg[max(0, i - 6):i], re.I)]
            # A price followed by "for 2 months / durante dos meses" is a time-limited promo, never the regular price.
            starts = sorted(c[0] for c in cands)
            cands = [c for c in cands if not re.search(
                DISNEY_PROMO_AFTER, seg[c[1]:min([s for s in starts if s > c[1]] + [c[1] + 45])], re.I)]
            # "Premium from X for 6 months, then Y/month": Y is the regular price.
            then = re.search(r"(?:Danach|then|thereafter|después|luego|depois|ensuite|puis|poi|daarna|därefter|następnie)", seg[:120], re.I)
            if cands and then:
                after = [c for c in cands if c[0] > then.end() and c[0] - then.end() < 25]
                if after:
                    i, j, v = after[0]
                    rows.append(_row("premium", "Premium", v, cc, ads=0, conf=0.8,
                                     context=ctx(t, m.start(), m.end() + j, 60) + " [promo price also shown]"))
                    return rows, None
            if cands:
                # Regular price = highest monthly price in the Premium block (lower ones are promos).
                i, j, v = max(cands, key=lambda c: c[2])
                promo = len({c[2] for c in cands}) > 1
                rows.append(_row("premium", "Premium", v, cc, ads=0, conf=0.75,
                                 context=ctx(t, m.start(), m.end() + j, 60) + (" [promo price also shown]" if promo else "")))
                return rows, None
    return [], "no_premium_monthly_price_in_html (JS-rendered or plan absent)"


# --------------------------------------------------------------------------- HBO Max / Paramount+ (headline price)
def headline_from(html, cc, service):
    t = soup_text(html)
    if service == "hbomax" and "Availability | HBO Max" in t[:60]:
        return [], "not_available_in_country"
    if service == "paramount" and "Paramount+ - Stream live TV" in t[:60] and cc != "us":
        return [], "not_available_in_country (generic page)"
    pats = [r"\b(?:Plans? (?:start )?(?:at|from)|Tarife ab|planes empiezan desde|planos a partir de|à partir de|a partir de|"
            r"a partire da|vanaf|już od|od|från|dès|desde|Desde|ab|Ab|from|starting at|Starts at)\b"]
    for p in pats:
        for m in re.finditer(p, t):
            seg = t[m.end():m.end() + 40]
            ps = list(find_prices(seg, cc))
            # Skip sports add-on prices ("€5/month ... sport add-on").
            if ps and re.search(r"add-on|add on|Zusatz|tillägg|pakiet dodatkowy", t[m.end() + ps[0][1]:m.end() + ps[0][1] + 50], re.I):
                continue
            if ps and re.search(MONTH, seg[ps[0][1]:ps[0][1] + 25], re.I):
                return [_row("lowest_monthly", "Lowest monthly plan ('from' price)", ps[0][2], cc, ads=None, conf=0.6,
                             context=ctx(t, m.start(), m.end() + ps[0][1], 60))], None
    return [], "no_from_price_found"


def hbomax(html, cc):
    return headline_from(html, cc, "hbomax")


def paramount(html, cc):
    return headline_from(html, cc, "paramount")


# --------------------------------------------------------------------------- US-only anchors
def youtubetv(html, cc):
    t = soup_text(html)
    m = re.search(r"main YouTube TV plan[^|]{0,120}?then (\$\d+(?:\.\d\d)?)/mo", t)
    if m:
        v = list(find_prices(m.group(1), cc))[0][2]
        return [_row("base", "YouTube TV main (base) plan, regular price", v, cc, ads=1, conf=0.95,
                     context=ctx(t, m.start(), m.end(), 40))], None
    return [], "base_plan_price_not_found"


def hulu(html, cc):
    t = soup_text(html)
    rows = []
    for lab, key, ads in [(r"Hulu \(With Ads\) \+ Live TV plan", "live_tv_with_ads", 1)]:
        v, c = label_price(t, cc, [lab], window=40)
        if v:
            rows.append(_row(key, lab.replace("\\", ""), v, cc, ads=ads, conf=0.8, context=c))
    return rows, (None if rows else "plan_prices_not_found")


# --------------------------------------------------------------------------- Peacock (US help article)
def peacock(html, cc):
    t = soup_text(html)
    rows = []
    for lab, key, ads in [(r"Peacock Select Tier for", "select", 1), (r"Peacock Premium plan at", "premium", 1),
                          (r"Peacock Premium Plus plan for", "premium_plus", 0)]:
        v, c = label_price(t, cc, [lab], window=25)
        if v:
            rows.append(_row(key, lab.replace(" for", "").replace(" at", ""), v, cc, ads=ads, conf=0.9, context=c))
    return rows, (None if rows else "plan_prices_not_found")


# --------------------------------------------------------------------------- Crunchyroll (JS-rendered /premium)
def crunchyroll(html, cc):
    t = soup_text(html)
    if "Pick Your Premium" not in t and "Mega Fan" not in t:
        return [], "plan_cards_not_rendered"
    rows = []
    for name, lab, key in [("Fan", r"\|\s*Fan\s*\|", "fan"), ("Mega Fan", r"\|\s*Mega Fan\s*\|", "mega_fan"),
                           ("Ultimate Fan", r"\|\s*Ultimate Fan\s*\|", "ultimate_fan")]:
        m = re.search(lab, t)
        if not m:
            continue
        seg = t[m.end():m.end() + 60]
        ps = list(find_prices(seg, cc))
        if not ps:
            continue
        i, j, v, raw = ps[0]
        unit = re.match(r"\s*/\s*(mo|yr)", seg[j:])
        if not unit:
            continue
        annual = unit.group(1) == "yr"
        rows.append(_row(key + ("_annual" if annual else ""), name + (" (annual)" if annual else ""), v, cc, ads=0,
                         billing="annual" if annual else "monthly", conf=0.9, context=ctx(t, m.start(), m.end() + j, 40)))
    return rows, (None if rows else "no_local_currency_price")


PARSERS = {"peacock": peacock, "crunchyroll": crunchyroll, "netflix": netflix, "spotify": spotify, "ytpremium": ytpremium, "deezer": deezer, "tidal": tidal,
           "applemusic": applemusic, "appletv": appletv, "disney": disney, "hbomax": hbomax,
           "paramount": paramount, "youtubetv": youtubetv, "hulu": hulu}
