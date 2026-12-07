#!/usr/bin/env python3
"""Notify IndexNow of changed canonical URLs after deployment. Dry run by default."""
import argparse,json,sys
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"site"))
from routes import route as canonical_route
ORIGIN="https://openapplybot.pages.dev"
STATE=Path.home()/".local/share/openapplybot/indexnow-state.json"
USER_AGENT="OpenApplyBot-Indexing/1.0 (+https://openapplybot.pages.dev/about/)"
def site_request(url):
    return Request(url,headers={"User-Agent":USER_AGENT,"Accept":"application/json, text/plain, text/html;q=0.8, */*;q=0.1","Cache-Control":"no-cache"})
def fetch(url):
    try:
        with urlopen(site_request(url),timeout=30) as r:return r.read()
    except HTTPError as exc:
        ray=exc.headers.get("CF-Ray","not supplied")
        detail=exc.read(200).decode("utf-8",errors="replace")
        raise SystemExit(f"Production verification failed: HTTP {exc.code} for {url}. CF-Ray: {ray}. Response: {detail!r}. Check public access and Cloudflare security events; no URLs submitted.") from None
    except URLError as exc:
        raise SystemExit(f"Production verification failed for {url}: {exc.reason}. No URLs submitted.") from None
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--apply",action="store_true")
    p.add_argument("--limit",type=int,default=1000)
    p.add_argument("--check",action="store_true",help="Verify live key and manifest without notifying")
    p.add_argument("--url",help="Test one canonical URL instead of a batch")
    p.add_argument("--endpoint",choices=("indexnow","bing"),default="indexnow")
    args=p.parse_args()
    if not 1<=args.limit<=10000:p.error("limit must be 1–10000")
    current=json.loads((ROOT/"site/dist/data/indexnow-manifest.json").read_text())
    if current["origin"]!=ORIGIN:raise SystemExit("Wrong origin")
    key=current["key"]
    def valid(url):
        u=urlsplit(url)
        return u.scheme=="https" and u.netloc==urlsplit(ORIGIN).netloc and not u.query and not u.fragment and not u.path.startswith(("/demo/","/tracker/","/jobs/demo/","/jobs/tracker/","/jobs/settings/","/sign-in/"))
    urls={u:h for u,h in current["urls"].items() if valid(u)}
    prior=json.loads(STATE.read_text()) if STATE.exists() else {}
    removed=sorted(u for u in prior if valid(u) and u not in urls)
    changed=sorted(u for u,h in urls.items() if prior.get(u)!=h)
    pending=(removed+changed)[:args.limit]
    if args.url:
        if args.url not in urls:p.error("URL is not in the canonical manifest")
        pending=[args.url]
    print(f"{len(changed)} new/changed; {len(removed)} removed; {len(pending)} selected. Dry run={not args.apply}")
    if not args.apply and not args.check:return
    if not pending and not args.check:return
    try:
        live=json.loads(fetch(ORIGIN+"/data/indexnow-manifest.json"))
    except (ValueError,UnicodeError):
        raise SystemExit("Production did not return a valid JSON manifest. Check for a challenge or HTML error; no URLs submitted.") from None
    if live!=current:raise SystemExit("Local and deployed manifests differ. Deploy the current build first; no URLs submitted.")
    key_url=ORIGIN+"/"+key+".txt"
    if fetch(key_url).decode().strip()!=key:raise SystemExit("Key file mismatch")
    print("Production manifest and key match:",key_url)
    if args.check:return
    confirmed=[]
    for u in pending:
        if u in urls:confirmed.append(u);continue
        try:
            with urlopen(site_request(u),timeout=15) as response:
                body=response.read(100000)
                destination=ORIGIN+canonical_route(urlsplit(u).path)
                if destination!=u and destination in urls and response.geturl()==destination:confirmed.append(u)
                elif "noindex" in response.headers.get("X-Robots-Tag","").lower() or b'content="noindex' in body:confirmed.append(u)
        except HTTPError as exc:
            if exc.code in (404,410):confirmed.append(u)
            else:print("Skipped",u,exc.code)
    if not confirmed:return
    payload={"host":urlsplit(ORIGIN).netloc,"key":key,"keyLocation":ORIGIN+"/"+key+".txt","urlList":confirmed}
    endpoint="https://api.indexnow.org/indexnow" if args.endpoint=="indexnow" else "https://www.bing.com/indexnow"
    req=Request(endpoint,data=json.dumps(payload).encode(),headers={"Content-Type":"application/json; charset=utf-8","User-Agent":USER_AGENT},method="POST")
    try:
        with urlopen(req,timeout=60) as response:
            if response.status not in (200,202):raise SystemExit(f"Unexpected IndexNow status: {response.status}")
            print("IndexNow accepted HTTP",response.status,"for",len(confirmed),"URLs; indexing is not guaranteed.")
    except HTTPError as exc:
        retry=exc.headers.get("Retry-After","not supplied")
        detail=exc.read(500).decode("utf-8",errors="replace")
        advice=" Verify the same host/key in Bing Webmaster Tools and check whether Bing can fetch the root key file. Stop batch retries until a single URL succeeds." if exc.code==403 else ""
        raise SystemExit(f"IndexNow rejected request: HTTP {exc.code}. Retry-After: {retry}. Response: {detail!r}.{advice} Local notification state unchanged.") from None
    except URLError as exc:
        raise SystemExit(f"IndexNow connection failed: {exc.reason}. Local notification state unchanged.") from None
    for u in confirmed:
        if u in urls:prior[u]=urls[u]
        else:prior.pop(u,None)
    STATE.parent.mkdir(parents=True,exist_ok=True)
    tmp=STATE.with_suffix(".tmp");tmp.write_text(json.dumps(prior,sort_keys=True));tmp.replace(STATE)
if __name__=="__main__":main()
