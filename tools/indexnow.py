"""Tell IndexNow (Bing, Yandex and others) which pages changed.

Usage: python3 tools/indexnow.py            -> sends every page in docs/sitemap.xml
       python3 tools/indexnow.py /pages/x    -> sends only the paths given
"""
import json, re, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOST = "m2mcollectibles.com"
key = (ROOT / "tools" / "indexnow-key.txt").read_text().strip()
if len(sys.argv) > 1:
    urls = [f"https://{HOST}{p if p.startswith('/') else '/' + p}" for p in sys.argv[1:]]
else:
    urls = re.findall(r"<loc>(.*?)</loc>", (ROOT / "docs" / "sitemap.xml").read_text())
body = json.dumps({"host": HOST, "key": key,
                   "keyLocation": f"https://{HOST}/{key}.txt", "urlList": urls}).encode()
req = urllib.request.Request("https://api.indexnow.org/indexnow", data=body,
                             headers={"Content-Type": "application/json; charset=utf-8"})
try:
    with urllib.request.urlopen(req, timeout=30) as r:
        print(r.status, f"sent {len(urls)} URLs")
except urllib.error.HTTPError as e:
    print(e.code, e.read()[:300])
