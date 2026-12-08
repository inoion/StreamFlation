"""Phase 2: price history from the Wayback Machine (free; max 1 req/s, backoff on 429/503).

For each service x country URL (current and historical URL variants), list captures 2023-2026 with
CDX (collapse=digest), keep the last capture in each calendar quarter, fetch the raw archived page
(id_ mode) and run the same parser as the live pipeline. Resumable: CDX results and pages are cached.

Usage: python scripts/wayback.py [--services spotify,applemusic] [--countries ..] [--cdx-only]
"""
import argparse
import concurrent.futures as cf
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, "src")
from streamflation.config import APPLE_PATH, COUNTRIES, DISNEY_LOCALE, SPOTIFY_PATH  # noqa: E402
from streamflation.db import connect  # noqa: E402
from streamflation.fetch import ROOT, fetch_wayback, wayback_cdx  # noqa: E402
from streamflation.parsers import PARSERS  # noqa: E402
from streamflation.tax import tax_status  # noqa: E402


def apple(c, prod):
    return f"https://www.apple.com/{APPLE_PATH.get(c, c + '/')}{prod}/"


SPOTIFY_LANGS = {"br": ["pt", "en"], "ca": ["en", "fr"], "ch": ["de", "fr", "en"], "il": ["en", "he"],
                 "in": ["en", "hi"], "id": ["en", "id"], "th": ["en", "th"], "mx": ["en"], "ar": ["en"]}


# service -> function(country) -> list of URL variants to query in CDX (old URLs included)
URLS = {
    "spotify": lambda c: [f"https://www.spotify.com/{SPOTIFY_PATH.get(c, c)}/premium/"]
    + [f"https://www.spotify.com/{c}-{lang}/premium/" for lang in SPOTIFY_LANGS.get(c, ["en"])],
    "applemusic": lambda c: [apple(c, "apple-music")],
    "appletv": lambda c: [apple(c, "apple-tv-plus"), apple(c, "apple-tv")],
    "disney": lambda c: [f"https://www.disneyplus.com/{DISNEY_LOCALE[c]}"] if c in DISNEY_LOCALE else [],
    "netflix": lambda c: ["https://help.netflix.com/en/node/24926"] if c == "us" else [],
    "youtubetv": lambda c: ["https://tv.youtube.com/welcome/"] if c == "us" else [],
    "peacock": lambda c: ["https://www.peacocktv.com/help/article/how-much-does-a-peacock-subscription-cost"] if c == "us" else [],
}

ap = argparse.ArgumentParser()
ap.add_argument("--services", default=",".join(URLS))
ap.add_argument("--countries", default=",".join(COUNTRIES))
ap.add_argument("--start", default="2023")
ap.add_argument("--end", default="2026")
ap.add_argument("--cdx-only", action="store_true")
a = ap.parse_args()

db = connect()
CDX_CACHE = ROOT / "data" / "raw" / "wayback_cdx"
CDX_CACHE.mkdir(parents=True, exist_ok=True)


def quarter(ts):
    return f"{ts[:4]}Q{(int(ts[4:6]) - 1) // 3 + 1}"


def cdx_cached(url):
    f = CDX_CACHE / (url.replace("://", "_").replace("/", "_") + f"_{a.start}_{a.end}.json")
    if f.exists():
        return json.loads(f.read_text())
    rows = wayback_cdx(url, a.start, a.end, db=db)
    f.write_text(json.dumps(rows))
    return rows


stats = []
for sid in a.services.split(","):
    for cc in a.countries.split(","):
        urls = URLS[sid](cc)
        caps = []
        for u in urls:
            caps += [r for r in cdx_cached(u) if r.get("mimetype", "").startswith("text/html")]
        per_q = {}
        for r in sorted(caps, key=lambda r: r["timestamp"]):
            per_q[quarter(r["timestamp"])] = r  # keep last capture in each quarter
        got = 0
        if not a.cdx_only:
            caps_q = sorted(per_q.items())
            # Parallel fetches share one global 1 req/s throttle (archive.org key in fetch.py).
            with cf.ThreadPoolExecutor(6) as ex:
                fetched = list(ex.map(lambda qr: fetch_wayback(qr[1]["timestamp"], qr[1]["original"], db=None), caps_q))
            for (q, r), (st, html, p) in zip(caps_q, fetched):
                if st != 200 or not html:
                    continue
                try:
                    rows, reason = PARSERS[sid](html, cc)
                except Exception as e:
                    rows, reason = [], f"parser_error: {e}"
                day = f"{r['timestamp'][:4]}-{r['timestamp'][4:6]}-{r['timestamp'][6:8]}"
                if not rows:
                    db.execute("INSERT OR REPLACE INTO not_shown VALUES (?,?,?,?,?,?,?)",
                               (sid, cc, day, "wayback", r["original"], reason, str(p.relative_to(ROOT))))
                    continue
                got += 1
                for row in rows:
                    plan_id = f"{sid}:{row['plan_key']}"
                    db.execute("INSERT OR IGNORE INTO plans VALUES (?,?,?,?,?,?)",
                               (plan_id, sid, row["plan_key"], None, row["has_ads"], row["billing"]))
                    db.execute("""INSERT OR REPLACE INTO prices(plan_id,iso2,observed_date,source,source_url,
                        snapshot_timestamp,amount_local,currency,tax_included,promo_flag,raw_path,parse_confidence,
                        notes,plan_label_raw) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                               (plan_id, cc, day, "wayback", r["original"], r["timestamp"], row["amount"],
                                row["currency"], tax_status(sid, cc, html), row["promo"], str(p.relative_to(ROOT)),
                                round(row["confidence"] * 0.9, 2), row["context"], row["plan_label_raw"]))
                db.commit()
        stats.append((sid, cc, len(caps), len(per_q), got))
        print(f"{sid:11} {cc} captures={len(caps):4} quarters={len(per_q):2} parsed={got:2}", flush=True)

tot_q = sum(s[3] for s in stats)
tot_g = sum(s[4] for s in stats)
print(f"TOTAL quarters with capture={tot_q} parsed_with_price={tot_g} hit_rate={tot_g / max(tot_q, 1):.0%}")
