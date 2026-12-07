#!/usr/bin/env python3
"""Optional operator-side company favicon cache; no browser requests or paid API.
Run deliberately before publishing. Respect provider terms; initials are always available.
"""
import argparse
import io
import json
import re
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit",type=int,default=100)
    parser.add_argument("--refresh",action="store_true")
    args=parser.parse_args()
    manifest=json.loads((ROOT/"backend/app/scrapers/manifest.json").read_text())
    target=ROOT/"site/assets/company-icons"
    target.mkdir(exist_ok=True)
    domains=sorted({s.get("official_domain","").lower() for s in manifest if isinstance(s.get("official_domain"),str)})
    count=0
    for domain in domains:
        if count>=max(0,min(args.limit,500)):break
        if not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}",domain):continue
        path=target/(domain+".png")
        if path.exists() and not args.refresh:continue
        count+=1
        try:
            request=Request("https://www.google.com/s2/favicons?"+urlencode({"domain":domain,"sz":64}),headers={"User-Agent":"OpenApplyBot favicon cache"})
            with urlopen(request,timeout=8) as response:data=response.read(262145)
            if len(data)>262144:continue
            with Image.open(io.BytesIO(data)) as img:
                if not 16<=img.width<=512 or not 16<=img.height<=512:continue
                image=img.convert("RGBA");image.thumbnail((64,64))
                image.save(path,format="PNG",optimize=True)
            print("Cached",domain)
        except Exception as exc:
            print("Skipped",domain,type(exc).__name__)
if __name__=="__main__":main()
