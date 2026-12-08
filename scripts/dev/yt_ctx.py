import sys, gzip, re

UNI = re.compile(r"\\u([0-9a-fA-F]{4})")
HEX = re.compile(r"\\x([0-9a-fA-F]{2})")

for fn in sys.argv[1:]:
    b = gzip.decompress(open(fn, "rb").read()).decode()
    b = UNI.sub(lambda m: chr(int(m.group(1), 16)), b)
    b = HEX.sub(lambda m: chr(int(m.group(1), 16)), b)
    print("==", fn[-40:])
    for m in list(re.finditer(r"/month", b))[:5]:
        print(repr(b[m.start() - 200 : m.end() + 20]))
