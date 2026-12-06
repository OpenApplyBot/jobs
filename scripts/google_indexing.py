#!/usr/bin/env python3
"""Dry-run by default. Notify Google only about deployed, eligible JobPosting pages."""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen, Request
from urllib.error import HTTPError
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
ORIGIN="https://openapplybot.pages.dev"
ENDPOINT="https://indexing.googleapis.com/v3/urlNotifications:publish"
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--apply",action="store_true",help="Send notifications using an authorized Google service account")
    p.add_argument("--limit",type=int,default=100)
    args=p.parse_args()
    if not 1<=args.limit<=200:p.error("limit must be 1–200")
    manifest=json.loads((ROOT/"site/dist/data/indexing-eligible.json").read_text())
    urls=[u for u in manifest["eligible"] if re.fullmatch(re.escape(ORIGIN)+r"/jobs/[0-9a-f]{24}/",u)]
    print(f"{len(urls)} eligible local URLs; dry run={not args.apply}")
    if not args.apply:
        for u in urls[:args.limit]:print(u)
        return
    from google.auth import default
    from google.auth.transport.requests import Request as AuthRequest
    creds,_=default(scopes=["https://www.googleapis.com/auth/indexing"])
    creds.refresh(AuthRequest())
    state_path=Path.home()/".local/share/openapplybot/indexing-notifications.json"
    state_path.parent.mkdir(parents=True,exist_ok=True)
    sent=json.loads(state_path.read_text()) if state_path.exists() else {}
    count=0
    import hashlib
    def notify(url,kind,fingerprint):
        nonlocal count
        req=Request(ENDPOINT,data=json.dumps({"url":url,"type":kind}).encode(),headers={"Authorization":"Bearer "+creds.token,"Content-Type":"application/json"},method="POST")
        with urlopen(req,timeout=30) as response: response.read()
        count+=1
        if kind=="URL_DELETED":sent.pop(url,None)
        else:sent[url]=fingerprint
        tmp=state_path.with_suffix(".tmp");tmp.write_text(json.dumps(sent));tmp.replace(state_path)
        print(kind,url)
    # Removal is prioritized. Do not claim deletion for accessible pages.
    for url in list(sent):
        if count>=args.limit:break
        if url in urls or not re.fullmatch(re.escape(ORIGIN)+r"/jobs/[0-9a-f]{24}/",url):continue
        try:
            with urlopen(url,timeout=15) as response: response.read(1000)
            print("Review removed markup on still-live page:",url)
        except HTTPError as exc:
            if exc.code in (404,410):notify(url,"URL_DELETED","")
            else:print("Skip HTTP",exc.code,url)
    for url in urls:
        if count>=args.limit:break
        with urlopen(url,timeout=15) as response:
            page=response.read(2_000_000).decode("utf-8")
        match=re.search(r'<script type="application/ld\+json">(.+?)</script>',page,re.S)
        if not match or '"JobPosting"' not in match.group(1) or 'content="noindex' in page:continue
        fingerprint=hashlib.sha256(match.group(1).encode()).hexdigest()
        if sent.get(url)==fingerprint:continue
        notify(url,"URL_UPDATED",fingerprint)
    print(f"Sent {count} notifications; Google indexing is not guaranteed.")
if __name__=="__main__":main()
