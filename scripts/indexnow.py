#!/usr/bin/env python3
"""Notify IndexNow of changed canonical URLs after deployment. Dry run by default."""
import argparse,json
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1]
ORIGIN="https://openapplybot.pages.dev"
STATE=Path.home()/".local/share/openapplybot/indexnow-state.json"
def fetch(url):
    with urlopen(url,timeout=30) as r:return r.read()
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--apply",action="store_true")
    p.add_argument("--limit",type=int,default=1000)
    args=p.parse_args()
    if not 1<=args.limit<=10000:p.error("limit must be 1–10000")
    current=json.loads((ROOT/"site/dist/data/indexnow-manifest.json").read_text())
    if current["origin"]!=ORIGIN:raise SystemExit("Wrong origin")
    key=current["key"]
    def valid(url):
        u=urlsplit(url)
        return u.scheme=="https" and u.netloc==urlsplit(ORIGIN).netloc and not u.query and not u.fragment and not u.path.startswith(("/demo/","/tracker/"))
    urls={u:h for u,h in current["urls"].items() if valid(u)}
    prior=json.loads(STATE.read_text()) if STATE.exists() else {}
    removed=sorted(u for u in prior if valid(u) and u not in urls)
    changed=sorted(u for u,h in urls.items() if prior.get(u)!=h)
    pending=(removed+changed)[:args.limit]
    print(f"{len(changed)} new/changed; {len(removed)} removed; {len(pending)} selected. Dry run={not args.apply}")
    if not args.apply or not pending:return
    if json.loads(fetch(ORIGIN+"/data/indexnow-manifest.json"))!=current:raise SystemExit("Local and deployed manifests differ. Deploy first.")
    if fetch(ORIGIN+"/"+key+".txt").decode().strip()!=key:raise SystemExit("Key file mismatch")
    confirmed=[]
    for u in pending:
        if u in urls:confirmed.append(u);continue
        try:
            with urlopen(u,timeout=15) as response:
                body=response.read(100000)
                if "noindex" in response.headers.get("X-Robots-Tag","").lower() or b'content="noindex' in body:confirmed.append(u)
        except HTTPError as exc:
            if exc.code in (404,410):confirmed.append(u)
            else:print("Skipped",u,exc.code)
    if not confirmed:return
    payload={"host":urlsplit(ORIGIN).netloc,"key":key,"keyLocation":ORIGIN+"/"+key+".txt","urlList":confirmed}
    req=Request("https://api.indexnow.org/indexnow",data=json.dumps(payload).encode(),headers={"Content-Type":"application/json; charset=utf-8"},method="POST")
    with urlopen(req,timeout=60) as response:
        if response.status not in (200,202):raise RuntimeError(response.status)
        print("IndexNow accepted HTTP",response.status,"for",len(confirmed),"URLs; indexing is not guaranteed.")
    for u in confirmed:
        if u in urls:prior[u]=urls[u]
        else:prior.pop(u,None)
    STATE.parent.mkdir(parents=True,exist_ok=True)
    tmp=STATE.with_suffix(".tmp");tmp.write_text(json.dumps(prior,sort_keys=True));tmp.replace(STATE)
if __name__=="__main__":main()
