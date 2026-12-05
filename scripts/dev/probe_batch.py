import re, sys, json, concurrent.futures as cf
sys.path.insert(0, "src")
from streamflation.fetch import fetch_geo
from bs4 import BeautifulSoup
pat = re.compile(r"(?:R\$|CA\$|A\$|NZ\$|S\$|MX\$|COP|CLP|ARS|CHF|zł|Rp|₹|€|£|¥|₩|฿|₪|\$|kr|lei|Ft)\s?\d[\d.,]*|\d[\d.,]*\s?(?:€|zł|kr|lei|Ft|円|원|CHF|₪)")
jobs = [l.split() for l in open(sys.argv[1]) if l.strip() and not l.startswith("#")]
def one(j):
    name, url, cc = j
    st, body, p = fetch_geo(url, cc, source="probe")
    soup = BeautifulSoup(body, "lxml") if body else None
    title = soup.title.get_text(strip=True)[:70] if soup and soup.title else ""
    text = soup.get_text(" ", strip=True) if soup else ""
    hits = list(dict.fromkeys(pat.findall(text)))[:10]
    raw = list(dict.fromkeys(pat.findall(body)))[:6]
    return f"{name:12} [{cc}] {st} {len(body)//1000}KB t={title!r}\n      text={hits}\n      html={raw}"
with cf.ThreadPoolExecutor(20) as ex:
    for line in ex.map(one, jobs): print(line)
