"""Only sources explicitly authorized by the operator may publish full descriptions.
A raw JobPosting object must carry its own genuine date, location and matching title.
Never invent dates from scrape time, eligibility from generic terms, or source permissions.
"""
from html.parser import HTMLParser
from datetime import date,datetime,timezone
import re
from html import unescape
from urllib.parse import urlsplit
from ats_facts import provider

class Plain(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.parts=[];self.skip=0
    def handle_starttag(self,t,a):
        if t in ("script","style"):self.skip+=1
        if t in ("p","br","li","div","h1","h2","h3","h4","h5","h6"):self.parts.append("\n")
    def handle_endtag(self,t):
        if t in ("script","style"):self.skip=max(0,self.skip-1)
        if t in ("p","li","div","h1","h2","h3","h4","h5","h6"):self.parts.append("\n")
    def handle_data(self,d):
        if not self.skip:self.parts.append(d)
def plain(value):
    p=Plain();p.feed(unescape(str(value or "")));return "\n".join(x.strip() for x in "".join(p.parts).splitlines() if x.strip())
def authorized_details(row,projected,policy,now):
    if not isinstance(policy,dict) or policy.get("redistribution_allowed") is not True or not str(policy.get("permission_reference","")).strip():return None
    raw=row.get("raw_payload")
    if not isinstance(raw,dict):return None
    obj=raw
    kind=provider(projected["url"])
    schema=obj.get("@type")=="JobPosting" or isinstance(obj.get("@type"),list) and "JobPosting" in obj["@type"]
    if schema:
        if str(obj.get("title","")).strip()!=projected["title"] or obj.get("url")!=projected["url"]:return None
        desc=plain(obj.get("description"))
    elif kind=="greenhouse" and str(obj.get("id"))==str(row.get("source_job_id")) and obj.get("absolute_url")==row.get("url"):
        desc=plain(obj.get("content"))
    elif kind=="lever" and str(obj.get("id"))==str(row.get("source_job_id")) and obj.get("hostedUrl")==row.get("url"):
        sections=[plain(obj.get("descriptionPlain") or obj.get("description"))]
        for item in obj.get("lists") or []:
            if isinstance(item,dict):sections.extend([plain(item.get("text")),plain(item.get("content"))])
        sections.append(plain(obj.get("additionalPlain") or obj.get("additional")))
        desc="\n\n".join(s for s in sections if s)
    elif kind=="ashby" and str(obj.get("id") or obj.get("jobPostingId") or obj.get("jobId"))==str(row.get("source_job_id")):
        desc=plain(obj.get("descriptionPlain") or obj.get("descriptionHtml") or obj.get("description"))
    elif kind in ("personio","teamtailor") and obj.get("provider")==kind and str(obj.get("id"))==str(row.get("source_job_id")) and obj.get("url")==row.get("url") and obj.get("title")==projected["title"]:
        desc=plain(obj.get("description"))
    elif kind=="workday":
        detail=obj.get("jobPostingInfo")
        if not isinstance(detail,dict) or str(detail.get("jobReqId") or "")!=str(row.get("source_job_id")) or str(detail.get("title") or "").strip()!=projected["title"]:return None
        desc=plain(detail.get("jobDescription"))
    elif kind=="smartrecruiters" and str(obj.get("id") or "")==str(row.get("source_job_id")) and obj.get("ref")==row.get("url"):
        ad=obj.get("jobAd")
        sections=ad.get("sections") if isinstance(ad,dict) else None
        if not isinstance(sections,dict):return None
        desc="\n\n".join(label+"\n"+plain(sections[key].get("text")) for key,label in (("jobDescription","Responsibilities"),("qualifications","Qualifications"),("additionalInformation","Additional information")) if isinstance(sections.get(key),dict) and sections[key].get("text"))
    else:return None
    if not 100<=len(desc)<=30000:return None
    if re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",desc):return None
    out={"redistribution_allowed":True,"automatic":True,"source_url":projected["url"],"description":desc}
    if schema or projected.get("posted_date_verified") is True:
        posted=str(obj.get("datePosted") if schema else projected.get("posted_at") or "")[:10]
        try:
            if date.fromisoformat(posted)<=now.date() and posted==projected.get("posted_at"):out["datePosted"]=posted
        except ValueError:pass
    if schema:
        loc=obj.get("jobLocation")
        address=loc.get("address") if isinstance(loc,dict) else None
        if isinstance(address,dict) and re.fullmatch(r"[A-Z]{2}",str(address.get("addressCountry",""))) and address.get("addressLocality"):
            out["address"]={k:address[k] for k in ("addressCountry","addressLocality","addressRegion") if isinstance(address.get(k),str)}
    # Only extract explicit headings from an authorized description; no generated claims.
    current=None
    headings={"requirements":"requirements","qualifications":"requirements","minimum qualifications":"requirements","required qualifications":"requirements","preferred qualifications":"requirements","responsibilities":"responsibilities","key responsibilities":"responsibilities","what you will do":"responsibilities","benefits":"benefits","what we offer":"benefits","additional information":None,"about us":None}
    for line in desc.splitlines():
        key=line.strip().lower().rstrip(":")
        if key in headings:current=headings[key];continue
        if line.endswith(":") and len(line)<100:current=None;continue
        if current and 3<=len(line)<=500:
            target=out.setdefault(current,[])
            if len(target)<15:target.append(line.strip(" •-"))
    experience=re.search(r"\b(?:minimum of |at least )?(\d{1,2}(?:\s*[-–]\s*\d{1,2}|\+)?\s+years? of (?:professional |relevant |work )?experience)\b",desc,re.I)
    if experience:out["experience_text"]=experience.group(1)
    education=re.search(r"\b(?:bachelor['’]?s|master['’]?s|doctoral) degree\b",desc,re.I)
    if education:out["education_text"]=education.group(0)
    batches=set()
    for match in re.finditer(r"\b(?:graduating|graduation|graduation year|batch of|class of)\s*(?:in\s+|of\s+|:\s*)?((?:20[2-4]\d)(?:\s*(?:,|/|or|and)\s*20[2-4]\d)*)",desc,re.I):
        batches.update(int(x) for x in re.findall(r"20[2-4]\d",match.group(1)))
    if batches:out["graduation_batches"]=sorted(batches)
    if re.search(r"\b(?:this is a paid internship|paid internship program|internship is paid)\b",desc,re.I) and not re.search(r"\b(?:unpaid|not paid)\b",desc,re.I):out["paid"]=True
    if re.search(r"\boff[- ]campus (?:hiring|recruitment|drive)\b",desc,re.I):out["off_campus"]=True
    if re.search(r"\b(?:we (?:offer|provide) (?:visa |work visa )sponsorship|visa sponsorship is available)\b",desc,re.I) and not re.search(r"\b(?:no sponsorship|not sponsor|not available|cannot sponsor)\b",desc,re.I):out["visa_sponsorship"]=True
    valid=obj.get("validThrough") if schema else None
    if valid:
        try:
            expiry=datetime.fromisoformat(str(valid).replace("Z","+00:00"))
            if expiry.tzinfo is None:return None
            out["validThrough"]=expiry.isoformat()
            out["deadline"]=expiry.date().isoformat()
        except ValueError:return None
    return out
