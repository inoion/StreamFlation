"""Compact per-country scan of saved live pages: title + first price-like tokens."""
import gzip
import hashlib
import re
import sys

sys.path.insert(0, "src")
from bs4 import BeautifulSoup  # noqa: E402
from streamflation.config import COUNTRIES, SERVICES  # noqa: E402
from streamflation.fetch import raw_path  # noqa: E402

PAT = re.compile(r"(?:R\$|CA\$|A\$|NZ\$|S\$|MX\$|US\$|COP|CLP|ARS|CHF|SGD|AUD|NZD|CAD|MXN|EUR|USD|zł|Rp|₹|€|£|¥|₩|฿|₪|\$|kr|lei|Ft|JPY|KRW|IDR|THB)\s?\d[\d.,]*"
                 r"|\d[\d.,\s]*\s?(?:€|zł|kr|lei|Ft|円|원|CHF|₪|JPY|KRW|IDR|THB|ARS|COP|CLP|MXN|RON|HUF|PLN|SEK|บาท)")
svc = sys.argv[1]
for c in COUNTRIES:
    u = SERVICES[svc][2](c)
    if not u:
        continue
    p = raw_path("live", u, c)
    if not p.exists():
        print(f"{c}: missing")
        continue
    b = gzip.decompress(p.read_bytes()).decode("utf-8", "replace")
    s = BeautifulSoup(b, "lxml")
    t = s.title.get_text(strip=True)[:45] if s.title else ""
    txt = s.get_text(" ", strip=True)
    toks = list(dict.fromkeys(x.strip() for x in PAT.findall(txt)))[:7]
    print(f"{c} {hashlib.md5(b.encode()).hexdigest()[:6]} {len(b)//1000:>4}K {t!r:48} {toks}")
