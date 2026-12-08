"""Dump text around the pricing section of saved live pages: dump.py service cc[,cc] [anchor] [chars]"""
import gzip
import sys

sys.path.insert(0, "src")
from bs4 import BeautifulSoup  # noqa: E402
from streamflation.config import SERVICES  # noqa: E402
from streamflation.fetch import raw_path  # noqa: E402

s, ccs = sys.argv[1], sys.argv[2].split(",")
anchor = sys.argv[3] if len(sys.argv) > 3 else None
n = int(sys.argv[4]) if len(sys.argv) > 4 else 700
for c in ccs:
    p = raw_path("live", SERVICES[s][2](c), c)
    if not p.exists():
        print(f"== {s} {c}: no file")
        continue
    t = BeautifulSoup(gzip.decompress(p.read_bytes()).decode("utf-8", "replace"), "lxml").get_text(" | ", strip=True)
    i = t.find(anchor) if anchor else 0
    print(f"== {s} {c} (len {len(t)}) title={t[:80]!r}\n{t[max(i, 0):max(i, 0) + n]}\n")
