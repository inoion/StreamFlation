"""FX (one fixed date), CPI and PPP. All free APIs, raw responses saved under data/raw/api/.

FX: Frankfurter (ECB reference rates) for the currencies ECB publishes; ARS, CLP and COP are not
published by the ECB, so they come from the open fawazahmed0 currency-api snapshot for the SAME date.
CPI: World Bank FP.CPI.TOTL.ZG (annual %, actuals) + IMF WEO DataMapper PCPIPCH (2026 = IMF estimate).
PPP: World Bank PA.NUS.PPP (LCU per international $), latest year available per country.
"""
import sys

sys.path.insert(0, "src")
from streamflation.config import COUNTRIES, fx_date, live_date  # noqa: E402
from streamflation.db import connect  # noqa: E402
from streamflation.fetch import fetch_json  # noqa: E402

db = connect()
FX_DATE = fx_date(live_date(db))  # last ECB business day before the live crawl

# ---------------------------------------------------------------- FX
curs = sorted({v[1] for v in COUNTRIES.values()} - {"USD"})
fr = fetch_json(f"https://api.frankfurter.app/{FX_DATE}", params={"from": "USD"}, db=db)
got = fr["rates"]
db.execute("DELETE FROM fx_rates WHERE date=?", (FX_DATE,))
db.execute("INSERT INTO fx_rates VALUES (?,?,?,?)", (FX_DATE, "USD", 1.0, "identity"))
for c in curs:
    if c in got:
        db.execute("INSERT INTO fx_rates VALUES (?,?,?,?)", (FX_DATE, c, got[c], f"Frankfurter/ECB {fr['date']}"))
missing = [c for c in curs if c not in got]
if missing:
    fa = fetch_json(f"https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@{FX_DATE}/v1/currencies/usd.json", db=db)
    for c in missing:
        rate = fa["usd"].get(c.lower())
        if rate:
            db.execute("INSERT INTO fx_rates VALUES (?,?,?,?)", (FX_DATE, c, rate, f"fawazahmed0 currency-api {fa['date']}"))
db.commit()
print("FX rows:", db.execute("SELECT count(*) FROM fx_rates WHERE date=?", (FX_DATE,)).fetchone()[0],
      "of", len(curs) + 1, "| ECB date used:", fr["date"])

# ---------------------------------------------------------------- World Bank helpers
ISO3 = {"us": "USA", "ca": "CAN", "mx": "MEX", "br": "BRA", "ar": "ARG", "cl": "CHL", "co": "COL", "gb": "GBR",
        "de": "DEU", "fr": "FRA", "es": "ESP", "it": "ITA", "nl": "NLD", "pl": "POL", "se": "SWE", "ch": "CHE",
        "ro": "ROU", "hu": "HUN", "in": "IND", "jp": "JPN", "kr": "KOR", "id": "IDN", "sg": "SGP", "th": "THA",
        "il": "ISR", "au": "AUS", "nz": "NZL"}
codes = ";".join(ISO3[c] for c in COUNTRIES)
inv = {v: k for k, v in ISO3.items()}


def wb(indicator, years="2022:2026"):
    out = fetch_json(f"https://api.worldbank.org/v2/country/{codes}/indicator/{indicator}",
                     params={"format": "json", "date": years, "per_page": 2000}, db=db)
    return [r for r in out[1] if r["value"] is not None]


db.execute("DELETE FROM cpi")
n = 0
for r in wb("FP.CPI.TOTL.ZG"):
    db.execute("INSERT OR REPLACE INTO cpi VALUES (?,?,?,?)",
               (inv[r["countryiso3code"]], r["date"], r["value"], "World Bank FP.CPI.TOTL.ZG (annual %, actual)"))
    n += 1
try:  # optional: IMF DataMapper refuses non-browser clients (403); we do not spoof a browser.
    imf = fetch_json("https://www.imf.org/external/datamapper/api/v1/PCPIPCH",
                     params={"periods": "2023,2024,2025,2026"}, db=db)
    for iso3, series in imf["values"]["PCPIPCH"].items():
        if iso3 in inv:
            for yr, v in series.items():
                db.execute("INSERT OR REPLACE INTO cpi VALUES (?,?,?,?)",
                           (inv[iso3], yr, v, "IMF WEO PCPIPCH (annual avg %, 2026 = IMF estimate)"))
                n += 1
except Exception as e:
    print("IMF CPI skipped:", str(e)[:80])
db.commit()
print("CPI rows:", n)

db.execute("DELETE FROM ppp")
for r in wb("PA.NUS.PPP"):
    db.execute("INSERT OR REPLACE INTO ppp VALUES (?,?,?,?)",
               (inv[r["countryiso3code"]], int(r["date"]), r["value"], "World Bank PA.NUS.PPP (LCU per intl $)"))
db.commit()
for row in db.execute("SELECT iso2, max(year) FROM ppp GROUP BY iso2 ORDER BY 2 LIMIT 3"):
    print("PPP oldest-latest:", row)
print("PPP countries:", db.execute("SELECT count(DISTINCT iso2) FROM ppp").fetchone()[0])
