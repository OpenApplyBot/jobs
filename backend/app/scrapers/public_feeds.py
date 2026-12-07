"""Public employer board feeds. No credentials, guessed tenants, or bypasses."""
from urllib.parse import urlsplit, urljoin, quote
import re
import xml.etree.ElementTree as ET
from .common import get, normalize, clean

HOSTS={"personio":("jobs.personio.de","jobs.personio.com"),"breezy":("breezy.hr",),"bamboohr":("bamboohr.com",),"teamtailor":("teamtailor.com",),"rippling":("ats.rippling.com",)}
def identify(url):
    try:
        p=urlsplit(url)
        if p.scheme!="https" or p.username or p.password or p.port not in (None,443):return None
    except (TypeError,ValueError):return None
    h=p.hostname or ""
    for kind,suffixes in HOSTS.items():
        if any(h==s or h.endswith("."+s) for s in suffixes):
            if kind=="rippling":
                slug=p.path.strip("/").split("/")[0]
                if not re.fullmatch(r"[\w-]+",slug) or slug in ("api","jobs"):return None
                return kind,"https://ats.rippling.com/"+slug+"/jobs"
            if h in suffixes:return None
            return kind,"https://"+h
    return None

def xml(response):
    data=response.content
    if len(data)>32*1024*1024 or re.search(br"<!\s*(?:DOCTYPE|ENTITY)",data,re.I):raise ValueError("Unsafe or oversized XML")
    return ET.fromstring(data)

def text(node,key):
    return node.findtext(key) or ""

def address(loc):
    if not isinstance(loc,dict):return {}
    return {k:clean(loc.get(src)) for k,src in (("addressLocality","city"),("addressRegion","state"),("addressCountry","country")) if clean(loc.get(src))}

def record(kind,id,title,url,location=None,department=None,employment=None,description=None,date=None,company=None,raw=None,addresses=None,mode=None):
    # Preserve provider payload locally; project only allowlisted public fields.
    payload={"provider":kind,"id":str(id or ""),"title":clean(title),"url":url,"description":description,"source_date":date,"addresses":addresses or [],"work_mode":mode,"original":raw or {}}
    return normalize(id,title,url,location,department,employment,description,date,company,raw_payload=payload)

def scrape(url):
    target=identify(url)
    if not target:raise ValueError("Expected a supported public employer board URL")
    kind,base=target
    out=[]
    if kind=="personio":
        for n in xml(get(base+"/xml",params={"language":"en"})).findall(".//position"):
            sid=text(n,"id")
            desc="\n".join("<h3>"+text(x,"name")+"</h3>"+text(x,"value") for x in n.findall("./jobDescriptions/jobDescription"))
            out.append(record(kind,sid,text(n,"name"),base+"/job/"+quote(sid,safe=""),"; ".join(filter(None,[text(n,"office"),*(x.text or "" for x in n.findall("./additionalOffices/office"))])),text(n,"department"),text(n,"employmentType"),desc,text(n,"createdAt"),text(n,"subcompany")))
    elif kind=="breezy":
        jobs=get(base+"/json").json()
        if not isinstance(jobs,list):raise ValueError("Unexpected Breezy response")
        for j in jobs:
            loc=j.get("location") or {};a=address(loc)
            if not isinstance(loc,dict):loc={}
            out.append(record(kind,j.get("id"),j.get("name"),j.get("url") or base+"/p/"+quote(str(j.get("friendly_id") or ""),safe=""),", ".join(a.values()) or loc.get("name"),j.get("department"),(j.get("type") or {}).get("name"),None,j.get("published_date"),raw=j,addresses=[a] if a else [],mode="Remote" if loc.get("is_remote") is True else None))
    elif kind=="bamboohr":
        data=get(base+"/careers/list").json()
        jobs=data.get("result") if isinstance(data,dict) else data
        if not isinstance(jobs,list):raise ValueError("Unexpected BambooHR response")
        for j in jobs:
            sid=j.get("id");loc=j.get("location") or {};a=address(loc)
            out.append(record(kind,sid,j.get("jobOpeningName"),base+"/careers/"+quote(str(sid or ""),safe=""),", ".join(a.values()),j.get("departmentLabel"),j.get("employmentStatusLabel"),raw=j,addresses=[a] if a else []))
    elif kind=="teamtailor":
        for n in xml(get(base+"/jobs.rss")).findall(".//item"):
            link=text(n,"link");sid=text(n,"guid") or link
            fields={x.tag.rsplit("}",1)[-1]:x.text for x in n}
            addresses=[]
            for loc in n.iter():
                if loc.tag.rsplit("}",1)[-1]!="location":continue
                vals={x.tag.rsplit("}",1)[-1]:x.text for x in loc}
                a=address(vals)
                if a:addresses.append(a)
            mode={"fully":"Remote","hybrid":"Hybrid","none":"On-site"}.get(fields.get("remoteStatus"))
            out.append(record(kind,sid,text(n,"title"),link,"; ".join(", ".join(a.values()) for a in addresses),fields.get("department"),description=text(n,"description"),date=text(n,"pubDate"),addresses=addresses,mode=mode))
    elif kind=="rippling":
        slug=urlsplit(base).path.split("/")[1]
        endpoint="https://ats.rippling.com/api/v2/board/"+slug+"/jobs"
        for page in range(500):
            data=get(endpoint,params={"page":page}).json()
            jobs=data.get("items")
            if not isinstance(jobs,list):raise ValueError("Unexpected Rippling response")
            for j in jobs:
                locs=[address(x) for x in j.get("locations") or []];locs=[a for a in locs if a]
                dep=j.get("department")
                out.append(record(kind,j.get("id"),j.get("name"),j.get("url") or "", "; ".join(", ".join(a.values()) for a in locs),dep.get("name") if isinstance(dep,dict) else dep,raw=j,addresses=locs))
            if not jobs or page+1>=int(data.get("totalPages") or 1):break
        else:raise RuntimeError("Rippling pagination safety limit reached")
    return [j for j in out if j]

def connector(kind):
    def run(url):
        if not identify(url) or identify(url)[0]!=kind:raise ValueError("Expected "+kind+" public board URL")
        return scrape(url)
    return run
