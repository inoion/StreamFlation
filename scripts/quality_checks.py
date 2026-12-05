"""Pre-publication quality checks.

1. Re-fetch 10 random live prices through ScrapeOps (10 credits) and compare with the stored value.
2. Open 10 random saved raw pages, re-parse them and confirm the stored price is reproduced.
3. Check that every live row's currency equals the country's local currency.
4. List every service x country that was dropped, with the reason.
Writes data/outputs/quality_report.md
"""
import gzip
import random
import sqlite3
import sys

sys.path.insert(0, "src")
from streamflation.config import COUNTRIES, PAID_EXTRA, SERVICES, live_date  # noqa: E402
from streamflation.fetch import ROOT, fetch_geo  # noqa: E402
from streamflation.parsers import PARSERS  # noqa: E402

random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 18122026)
db = sqlite3.connect("data/streamflation.sqlite")
LIVE_DATE = live_date(db)
rows = db.execute("""SELECT plan_id, iso2, amount_local, currency, source_url, raw_path FROM prices
                     WHERE source='live' AND observed_date=?""", (LIVE_DATE,)).fetchall()
out = ["# Quality report", ""]


def reparse(html, sid, cc, plan_key):
    got, _ = PARSERS[sid](html, cc)
    return {r["plan_key"]: r["amount"] for r in got}.get(plan_key)


# 1. Re-fetch
out += ["## 1. Re-fetch 10 random live prices (fresh ScrapeOps request)", "",
        "| plan | country | stored | re-fetched | result |", "|---|---|---|---|---|"]
ok1 = 0
for plan_id, cc, amt, cur, url, _ in random.sample(rows, 10):
    sid, key = plan_id.split(":")
    st, html, _ = fetch_geo(url, cc, source="qc_refetch", force=True, extra=PAID_EXTRA.get(sid))
    new = reparse(html, sid, cc, key) if st == 200 else None
    res = "match" if new == amt else ("geo/parse miss on re-fetch" if new is None else "MISMATCH")
    ok1 += res == "match"
    out.append(f"| {plan_id} | {cc} | {amt:,.2f} {cur} | {'' if new is None else f'{new:,.2f}'} | {res} |")
out += ["", f"**{ok1}/10 matched.** A 'geo/parse miss' means the proxy exit served another country's page this time; "
        "the stored value is not affected.", ""]

# 2. Re-parse saved pages
out += ["## 2. Re-parse 10 random saved raw pages", "", "| plan | country | stored | re-parsed | result |",
        "|---|---|---|---|---|"]
ok2 = 0
for plan_id, cc, amt, cur, url, rp in random.sample(rows, 10):
    sid, key = plan_id.split(":")
    html = gzip.decompress((ROOT / rp).read_bytes()).decode("utf-8", "replace")
    new = reparse(html, sid, cc, key)
    ok2 += new == amt
    out.append(f"| {plan_id} | {cc} | {amt:,.2f} {cur} | {new} | {'match' if new == amt else 'MISMATCH'} |")
out += ["", f"**{ok2}/10 matched.**", ""]

# 3. Currency check
bad = [(p, c, cur) for p, c, _, cur, _, _ in rows if cur != COUNTRIES[c][1]]
out += ["## 3. Currency = local currency on every live row", "",
        f"{len(rows) - len(bad)}/{len(rows)} rows OK." + ("" if not bad else f" Problems: {bad}"), ""]

# 4. Dropped
out += ["## 4. Dropped service x country pairs (live)", "", "| service | country | reason |", "|---|---|---|"]
for sid, cc, reason in db.execute("""SELECT service_id, iso2, reason FROM not_shown
        WHERE source='live' AND observed_date=? ORDER BY 1,2""", (LIVE_DATE,)):
    out.append(f"| {sid} | {cc} | {reason} |")
not_sold = [(s, c) for s in SERVICES for c in COUNTRIES if SERVICES[s][2](c) is None]
out += ["", f"Not attempted (service not sold there by design, e.g. US-only): {len(not_sold)} pairs.",
        "Prime Video was excluded entirely: it is bundled with Amazon Prime and shows a standalone price in only a few countries."]

open("data/outputs/quality_report.md", "w", encoding="utf-8").write("\n".join(out))
print(f"refetch {ok1}/10, reparse {ok2}/10, currency bad={len(bad)} -> data/outputs/quality_report.md")
