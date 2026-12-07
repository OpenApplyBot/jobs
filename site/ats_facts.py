"""Public, factual ATS metadata with explicit provenance. No raw payload is exported."""
from datetime import datetime,timezone
from urllib.parse import urlsplit
import re
from math import isfinite

SKILLS=("Python","Java","JavaScript","TypeScript","SQL","C++","C#",".NET","Go","Rust","Kotlin","Swift","React","Angular","Vue","Node.js","FastAPI","Django","Flask","PostgreSQL","MySQL","Redis","Docker","Kubernetes","AWS","Azure","GCP","Terraform","GraphQL","Selenium","Playwright","Machine Learning","Deep Learning","PyTorch","TensorFlow","Excel","Tableau","Power BI","SAP","Salesforce","Figma","AutoCAD","Linux","DevOps","Cybersecurity")
def provider(url):
    host=urlsplit(url).hostname or ""
    for suffix,name in (("greenhouse.io","greenhouse"),("lever.co","lever"),("ashbyhq.com","ashby"),("smartrecruiters.com","smartrecruiters"),("myworkdayjobs.com","workday"),("jobs.personio.de","personio"),("jobs.personio.com","personio"),("breezy.hr","breezy"),("bamboohr.com","bamboohr"),("teamtailor.com","teamtailor"),("ats.rippling.com","rippling"),("workable.com","workable"),("recruitee.com","recruitee")):
        if host==suffix or host.endswith("."+suffix):return name
    return ""
def date_value(value,at):
    try:
        if isinstance(value,(int,float)) and not isinstance(value,bool):d=datetime.fromtimestamp(value/1000,timezone.utc)
        elif isinstance(value,str):d=datetime.fromisoformat(value.replace("Z","+00:00"))
        else:return ""
        date=d.date().isoformat()
        return date if date<=at[:10] else ""
    except (ValueError,TypeError,OverflowError,OSError):return ""
def skills(text):
    return [s for s in SKILLS if re.search(r"(?<![\w])"+re.escape(s)+r"(?![\w])",text,re.I)]
def public_facts(row,job,at):
    raw=row.get("raw_payload")
    if not isinstance(raw,dict):raw={}
    kind=provider(job["url"])
    out={"skills":skills(job["title"]+" "+job.get("department","")),"posted_date_verified":False}
    is_schema=raw.get("@type")=="JobPosting" or isinstance(raw.get("@type"),list) and "JobPosting" in raw["@type"]
    # Explicit datePosted and first_published are original posting dates; other timestamps aren't.
    if is_schema:
        loc=raw.get("jobLocation")
        addresses=[]
        for item in (loc if isinstance(loc,list) else [loc])[:30]:
            addr=item.get("address") if isinstance(item,dict) else None
            if not isinstance(addr,dict):continue
            safe={}
            for key in ("addressCountry","addressRegion","addressLocality"):
                v=addr.get(key)
                if key=="addressCountry" and isinstance(v,dict):v=v.get("name")
                if isinstance(v,str) and 0<len(v.strip())<=180:safe[key]=v.strip()
            if safe:addresses.append(safe)
        if addresses:out["addresses"]=addresses
        if raw.get("jobLocationType")=="TELECOMMUTE":out.update(work_mode="Remote",work_mode_source="JobPosting.jobLocationType")
        base=raw.get("baseSalary")
        if isinstance(base,dict) and isinstance(base.get("value"),dict):
            val=base["value"]
            currency=base.get("currency")
            period={"YEAR":"year","MONTH":"month","HOUR":"hour","WEEK":"week","DAY":"day"}.get(str(val.get("unitText","")).upper())
            low,high=val.get("minValue",val.get("value")),val.get("maxValue",val.get("value"))
            if all(isinstance(x,(int,float)) and not isinstance(x,bool) and isfinite(x) and 0<=x<=1e9 for x in (low,high)) and low<=high and isinstance(currency,str) and re.fullmatch(r"[A-Z]{3}",currency) and period:
                out.update(salary_min=low,salary_max=high,salary_currency=currency,salary_period=period,compensation=f"{currency} {low:,.0f} – {high:,.0f} / {period}")
        date=date_value(raw.get("datePosted"),at)
        if date:out.update(posted_at=date,posted_date_verified=True,posting_date_source="JobPosting.datePosted")
    elif kind=="greenhouse":
        date=date_value(raw.get("first_published"),at)
        out["posted_at"]=date
        if date:out.update(posted_date_verified=True,posting_date_source="Greenhouse.first_published")
    elif kind=="lever":
        out["posted_at"]=""
        date=date_value(raw.get("createdAt"),at)
        if date:out["source_created_at"]=date
    elif kind=="ashby":
        out["posted_at"]=""
        date=date_value(raw.get("publishedAt") or raw.get("publishedDate"),at)
        if date:out["source_published_at"]=date
    if kind in ("personio","breezy","bamboohr","teamtailor","rippling") and raw.get("provider")==kind and raw.get("url")==row.get("url") and str(raw.get("id"))==str(row.get("source_job_id")):
        addresses=[]
        for addr in (raw.get("addresses") or [])[:30]:
            if isinstance(addr,dict):
                safe={k:v.strip() for k,v in addr.items() if k in ("addressLocality","addressRegion","addressCountry") and isinstance(v,str) and 0<len(v.strip())<=180}
                if safe:addresses.append(safe)
        if addresses:out["addresses"]=addresses
        if raw.get("work_mode") in ("Remote","Hybrid","On-site"):out.update(work_mode=raw["work_mode"],work_mode_source=kind+" explicit workplace")
    if kind=="workday":
        detail=raw.get("jobPostingInfo")
        if isinstance(detail,dict):
            time_type=detail.get("timeType")
            if isinstance(time_type,str) and time_type.strip():out["employment_type"]=time_type.strip()[:100]
            family=detail.get("jobFamily")
            if isinstance(family,str) and family.strip():out["department"]=family.strip()[:150]
    if kind=="smartrecruiters":
        loc=raw.get("location")
        if isinstance(loc,dict):
            address={key:loc[src].strip() for key,src in (("addressCountry","country"),("addressRegion","region"),("addressLocality","city")) if isinstance(loc.get(src),str) and 0<len(loc[src].strip())<=180}
            if address:out["addresses"]=[address]
    mode=raw.get("workplaceType") if kind in ("lever","ashby") else None
    if isinstance(mode,str):
        m={"remote":"Remote","hybrid":"Hybrid","onsite":"On-site","on-site":"On-site"}.get(mode.lower())
        if m:out.update(work_mode=m,work_mode_source="ATS workplaceType")
    if kind=="ashby" and raw.get("isRemote") is True and not out.get("work_mode"):out.update(work_mode="Remote",work_mode_source="ATS isRemote")
    if kind in ("workable","recruitee"):
        addr={}
        for key,src in (("addressLocality","city"),("addressRegion","state"),("addressCountry","country" if kind=="workable" else "country_code")):
            value=raw.get(src)
            if isinstance(value,str) and 0<len(value.strip())<=180:addr[key]=value.strip()
        if addr:out["addresses"]=[addr]
        if (kind=="workable" and raw.get("telecommuting") is True) or (kind=="recruitee" and raw.get("remote") is True):out.update(work_mode="Remote",work_mode_source=kind+" remote flag")
        if kind=="recruitee" and raw.get("hybrid") is True:out.update(work_mode="Hybrid",work_mode_source="Recruitee hybrid flag")
    if kind=="ashby":
        comp=raw.get("compensation")
        components=comp.get("summaryComponents") if isinstance(comp,dict) else None
        if isinstance(components,list):
            salary_components=[x for x in components if isinstance(x,dict) and str(x.get("compensationType","")).lower()=="salary"]
            if len(salary_components)==1:
                v=salary_components[0];low,high=v.get("minValue"),v.get("maxValue");currency=v.get("currencyCode");period={"year":"year","annual":"year","month":"month","hour":"hour"}.get(str(v.get("interval","")).lower())
                if all(isinstance(x,(int,float)) and not isinstance(x,bool) and isfinite(x) and 0<=x<=1e9 for x in (low,high)) and low<=high and isinstance(currency,str) and re.fullmatch(r"[A-Z]{3}",currency) and period:
                    out.update(salary_min=low,salary_max=high,salary_currency=currency,salary_period=period,compensation=f"{currency} {low:,.0f} – {high:,.0f} / {period}")
    salary=raw.get("salaryRange") if kind=="lever" else None
    if isinstance(salary,dict):
        low,high=salary.get("min"),salary.get("max")
        currency,period=salary.get("currency"),salary.get("interval")
        periods={"per-year-salary":"year","per-month-salary":"month","per-hour-salary":"hour","per-year":"year","per-month":"month","per-hour":"hour"}
        if all(isinstance(v,(int,float)) and not isinstance(v,bool) and isfinite(v) and 0<=v<=1e9 for v in (low,high)) and low<=high and isinstance(currency,str) and re.fullmatch(r"[A-Z]{3}",currency) and isinstance(period,str) and period in periods:
            out.update(salary_min=low,salary_max=high,salary_currency=currency,salary_period=periods[period],compensation=f"{currency} {low:,.0f} – {high:,.0f} / {periods[period]}")
    return out
