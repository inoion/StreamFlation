"""Parse saved live pages into the prices / not_shown tables, plus a review CSV.

Usage: python scripts/parse_live.py [--day YYYY-MM-DD] [--services a,b] [--show]
"""
import argparse
import csv
import gzip
import sys
from datetime import date

sys.path.insert(0, "src")
from streamflation.config import COUNTRIES, SERVICES  # noqa: E402
from streamflation.db import connect  # noqa: E402
from streamflation.fetch import raw_path  # noqa: E402
from streamflation.parsers import PARSERS  # noqa: E402
from streamflation.tax import tax_status  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--day", default=date.today().isoformat())
ap.add_argument("--services", default=",".join(PARSERS))
ap.add_argument("--show", action="store_true")
a = ap.parse_args()

db = connect()
for cc, (name, cur, region, inc) in COUNTRIES.items():
    db.execute("INSERT OR REPLACE INTO countries VALUES (?,?,?,?,?)", (cc, name, cur, region, inc))
for sid, (name, cat, _, notes) in SERVICES.items():
    db.execute("INSERT OR REPLACE INTO services VALUES (?,?,?,?)", (sid, name, cat, notes))

DOLLAR = {"CAD", "MXN", "ARS", "CLP", "COP", "AUD", "NZD", "SGD"}
IP_GEO = {"ytpremium", "deezer", "tidal", "netflix", "crunchyroll"}


def us_vector(sid):
    url = SERVICES[sid][2]("us")
    p = raw_path("live", url, "us", a.day) if url else None
    if not p or not p.exists():
        return None
    rows, _ = PARSERS[sid](gzip.decompress(p.read_bytes()).decode("utf-8", "replace"), "us")
    return sorted((r["plan_key"], r["amount"]) for r in rows) or None


review = []
for sid in a.services.split(","):
    usv = us_vector(sid) if sid in IP_GEO else None
    db.execute("DELETE FROM prices WHERE plan_id LIKE ? AND observed_date=? AND source='live'", (f"{sid}:%", a.day))
    db.execute("DELETE FROM not_shown WHERE service_id=? AND observed_date=? AND source='live'", (sid, a.day))
    for cc in COUNTRIES:
        url = SERVICES[sid][2](cc)
        if not url:
            continue
        p = raw_path("live", url, cc, a.day)
        if not p.exists():
            reason = "fetch_failed_or_not_fetched"
            db.execute("INSERT OR REPLACE INTO not_shown VALUES (?,?,?,?,?,?,?)", (sid, cc, a.day, "live", url, reason, ""))
            continue
        html = gzip.decompress(p.read_bytes()).decode("utf-8", "replace")
        try:
            rows, reason = PARSERS[sid](html, cc)
        except Exception as e:  # parser bug: record, never guess
            rows, reason = [], f"parser_error: {type(e).__name__}: {e}"[:200]
        if rows and cc != "us" and usv and rows[0]["currency"] in DOLLAR                 and sorted((r["plan_key"], r["amount"]) for r in rows) == usv:
            rows, reason = [], "geo_mismatch: identical to US dollar prices"
        if not rows:
            db.execute("INSERT OR REPLACE INTO not_shown VALUES (?,?,?,?,?,?,?)",
                       (sid, cc, a.day, "live", url, reason, str(p.relative_to(p.parents[4]))))
            if a.show:
                print(f"  -- {sid:11} {cc} NOT_SHOWN {reason}")
            continue
        for r in rows:
            plan_id = f"{sid}:{r['plan_key']}"
            db.execute("INSERT OR IGNORE INTO plans VALUES (?,?,?,?,?,?)",
                       (plan_id, sid, r["plan_key"], None, r["has_ads"], r["billing"]))
            tx = tax_status(sid, cc, html)
            db.execute("""INSERT OR REPLACE INTO prices(plan_id,iso2,observed_date,source,source_url,snapshot_timestamp,
                amount_local,currency,tax_included,promo_flag,raw_path,parse_confidence,notes,plan_label_raw)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                       (plan_id, cc, a.day, "live", url, None, r["amount"], r["currency"], tx, r["promo"],
                        str(p.relative_to(p.parents[4])), r["confidence"], r["context"], r["plan_label_raw"]))
            review.append(dict(service=sid, country=cc, plan=r["plan_key"], amount=r["amount"],
                               currency=r["currency"], tax_included=tx, conf=r["confidence"], context=r["context"]))
            if a.show:
                print(f"  {sid:11} {cc} {r['plan_key']:14} {r['amount']:>12,.2f} {r['currency']}  [{tx}]")
db.commit()

out = "data/outputs/review_live.csv"
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(review[0].keys()) if review else ["service"])
    w.writeheader()
    w.writerows(review)
print(f"{len(review)} price rows -> {out}")
