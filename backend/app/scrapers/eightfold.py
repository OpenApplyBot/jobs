"""Public Eightfold job search. Tenant IDs are explicit, not inferred from brand names."""
import os
import time
from urllib.parse import urlsplit, urljoin
from .common import get, normalize, location_text, clean

MAX_PAGES=max(1,min(1000,int(os.getenv("EIGHTFOLD_MAX_PAGES","500"))))
PAGE_DELAY=max(.5,float(os.getenv("EIGHTFOLD_PAGE_DELAY","1")))

def parse_page(payload, portal, domain, company):
    if not isinstance(payload,dict):
        raise ValueError("Eightfold response is not an object")
    data=payload.get("data",payload)
    if not isinstance(data,dict) or not isinstance(data.get("positions"),list):
        raise ValueError("Eightfold response has no positions array")
    rows=data["positions"]
    total=data.get("count",data.get("total"))
    out=[]
    host=urlsplit(portal).hostname
    for item in rows:
        if not isinstance(item,dict):continue
        ident=item.get("id") or item.get("positionId") or item.get("position_id")
        title=item.get("name") or item.get("title") or item.get("jobTitle")
        if not ident or not title:continue
        path=item.get("positionUrl") or item.get("canonicalPositionUrl") or item.get("position_url")
        url=urljoin(portal,path) if isinstance(path,str) and path else f"{portal}/careers/job/{ident}?domain={domain}"
        parsed=urlsplit(url)
        if parsed.scheme!="https" or parsed.hostname!=host or "/careers/job/" not in parsed.path:
            url=f"{portal}/careers/job/{ident}?domain={domain}"
        location=location_text(item.get("locations") or item.get("location") or item.get("atsLocations"))
        row=normalize(ident,title,url,location,clean(item.get("department") or item.get("jobCategory")),clean(item.get("employmentType")),posted_at=item.get("postedDate") or item.get("t_create"),company=company,raw_payload=item,apply_url=url)
        if row:out.append(row)
    return rows,out,total

def scrape(careers_url,domain,company):
    p=urlsplit(careers_url)
    if p.scheme!="https" or not p.hostname:raise ValueError("Invalid Eightfold careers portal")
    portal=f"https://{p.hostname}"
    seen={};start=0
    for page in range(MAX_PAGES):
        if page:time.sleep(PAGE_DELAY)
        payload=get(portal+"/api/pcsx/search",params={"domain":domain,"query":"","location":"","start":start,"sort_by":"timestamp","hl":"en"}).json()
        raw,rows,total=parse_page(payload,portal,domain,company)
        if not raw:
            if isinstance(total,int) and start<total:raise RuntimeError("Eightfold ended before advertised total")
            break
        before=len(seen)
        for row in rows:seen[row["source_job_id"]]=row
        if len(seen)==before:raise RuntimeError("Eightfold repeated page or invalid records")
        start+=len(raw)
        if isinstance(total,int) and start>=total:break
        print(f"[Eightfold] Page {page+1}: {len(seen)} jobs",flush=True)
    else:
        print("[Eightfold] Configured page limit reached",flush=True)
    return list(seen.values())
