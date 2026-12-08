"""Check which countries ScrapeOps actually exits from (1 credit each)."""
import sys, json, concurrent.futures as cf
sys.path.insert(0, "src")
from streamflation.fetch import fetch_geo
from streamflation.db import connect
db = connect()
cc = sys.argv[1].split(",")
def one(c):
    st, body, _ = fetch_geo("https://ipinfo.io/json", c, db=None, source="geocheck")
    try: got = json.loads(body).get("country")
    except Exception: got = body[:80]
    return c, st, got
with cf.ThreadPoolExecutor(10) as ex:
    for c, st, got in ex.map(one, cc):
        print(c, st, got, "OK" if str(got).lower()==c else "MISMATCH")
