"""rawgrep.py service cc regex [n] [width] - grep the decoded raw HTML of a saved live page."""
import gzip
import re
import sys

sys.path.insert(0, "src")
from streamflation.config import SERVICES  # noqa: E402
from streamflation.fetch import raw_path  # noqa: E402

UNI = re.compile(r"\\u([0-9a-fA-F]{4})")
s, c, rx = sys.argv[1], sys.argv[2], sys.argv[3]
n = int(sys.argv[4]) if len(sys.argv) > 4 else 5
w = int(sys.argv[5]) if len(sys.argv) > 5 else 200
b = gzip.decompress(raw_path("live", SERVICES[s][2](c), c).read_bytes()).decode("utf-8", "replace")
b = UNI.sub(lambda m: chr(int(m.group(1), 16)), b)
ms = list(re.finditer(rx, b))
print(f"{len(ms)} matches")
for m in ms[:n]:
    print(repr(b[max(0, m.start() - w):m.end() + w]), "\n")
