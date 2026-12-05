import sys, gzip, glob, re
from bs4 import BeautifulSoup
f = sys.argv[1]; needle = sys.argv[2]; n=int(sys.argv[3]) if len(sys.argv)>3 else 4
body = gzip.decompress(open(f,'rb').read()).decode('utf-8','replace')
mode = sys.argv[4] if len(sys.argv)>4 else 'text'
src = BeautifulSoup(body,'lxml').get_text(" | ", strip=True) if mode=='text' else body
for m in list(re.finditer(re.escape(needle), src))[:n]:
    print("...", src[max(0,m.start()-250):m.end()+150].replace("\n"," "), "...\n")
