"""Phase 0 probe: fetch URL via ScrapeOps for given countries; print size, title, price-like snippets."""
import re, sys
sys.path.insert(0, "src")
from streamflation.fetch import fetch_geo
from streamflation.db import connect
from bs4 import BeautifulSoup

db = connect()
url, countries = sys.argv[1], sys.argv[2].split(",")
pat = re.compile(r"(?:[$€£¥₹₺₦R]|R\$|zł|USD|EUR|GBP|INR|TRY|BRL|MXN|ARS|JPY|AUD|ZAR|PLN|NGN|CA\$|A\$|Rp|kr)\s?\d[\d.,]*|\d[\d.,]*\s?(?:€|zł|₺|TL|kr|円|USD|EUR)")
for c in countries:
    u = url.replace("{cc}", c)
    st, body, p = fetch_geo(u, c, db=db, source="probe")
    soup = BeautifulSoup(body, "lxml") if body else None
    title = soup.title.get_text(strip=True)[:80] if soup and soup.title else ""
    text = soup.get_text(" ", strip=True) if soup else ""
    hits = list(dict.fromkeys(pat.findall(text)))[:12]
    print(f"[{c}] {st} {len(body)}B title={title!r}\n    prices={hits}")
