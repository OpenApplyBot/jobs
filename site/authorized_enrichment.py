"""Only sources explicitly authorized by the operator may publish full descriptions.
A raw JobPosting object must carry its own genuine date, location and matching title.
Never invent dates from scrape time, eligibility from generic terms, or source permissions.
"""
from html.parser import HTMLParser
from datetime import date,datetime,timezone
import re

class Plain(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.parts=[];self.skip=0
    def handle_starttag(self,t,a):
        if t in ("script","style"):self.skip+=1
        if t in ("p","br","li","div"):self.parts.append("\n")
    def handle_endtag(self,t):
        if t in ("script","style"):self.skip=max(0,self.skip-1)
    def handle_data(self,d):
        if not self.skip:self.parts.append(d)
def plain(value):
    p=Plain();p.feed(str(value or ""));return "\n".join(x.strip() for x in "".join(p.parts).splitlines() if x.strip())
def authorized_details(row,projected,policy,now):
    if not isinstance(policy,dict) or policy.get("redistribution_allowed") is not True or not str(policy.get("permission_reference","")).strip():return None
    raw=row.get("raw_payload")
    if not isinstance(raw,dict):return None
    obj=raw
    if obj.get("@type")!="JobPosting":return None
    if str(obj.get("title","")).strip()!=projected["title"]:return None
    raw_url=obj.get("url")
    if raw_url!=projected["url"]:return None
    posted=str(obj.get("datePosted") or "")[:10]
    try:
        if date.fromisoformat(posted)>now.date() or posted!=projected.get("posted_at"):return None
    except ValueError:return None
    loc=obj.get("jobLocation")
    if not isinstance(loc,dict):return None
    address=loc.get("address")
    if not isinstance(address,dict) or not re.fullmatch(r"[A-Z]{2}",str(address.get("addressCountry",""))) or not address.get("addressLocality"):return None
    desc=plain(obj.get("description"))
    if not 100<=len(desc)<=30000:return None
    # Reject contact emails and telephone-like strings from automatic publication.
    if re.search(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",desc):return None
    out={"redistribution_allowed":True,"source_url":projected["url"],"datePosted":posted,"description":desc,"address":{k:address[k] for k in ("addressCountry","addressLocality","addressRegion") if isinstance(address.get(k),str)}}
    valid=obj.get("validThrough")
    if valid:
        try:
            expiry=datetime.fromisoformat(str(valid).replace("Z","+00:00"))
            if expiry.tzinfo is None:return None
            out["validThrough"]=expiry.isoformat()
        except ValueError:return None
    return out
