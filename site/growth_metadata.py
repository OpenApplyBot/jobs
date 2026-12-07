"""Conservative public metadata: missing evidence stays unknown."""
import re
from datetime import datetime,timezone
CITIES={"Pune":("pune","poona"),"Mumbai":("mumbai","bombay"),"Bengaluru":("bengaluru","bangalore"),"Hyderabad":("hyderabad",),"Delhi":("delhi","new delhi"),"Chennai":("chennai","madras"),"Noida":("noida",),"Gurugram":("gurugram","gurgaon"),"Kolkata":("kolkata","calcutta"),"Ahmedabad":("ahmedabad",)}
COUNTRIES={"India":("india","in"),"United States":("united states","usa","us"),"United Kingdom":("united kingdom","uk"),"Canada":("canada",),"Germany":("germany","deutschland"),"France":("france",),"Singapore":("singapore",),"Australia":("australia",)}
def word(text,term):
    return bool(re.search(r"(?<!\w)"+re.escape(term)+r"(?!\w)",text,re.I))
def split_labeled_title(title, location="", department=""):
    """Recover explicitly labeled fields from concatenated career-card text."""
    if not isinstance(title,str):return title,location,department
    match=re.fullmatch(r"(.+?)\s+Location:\s*(.+?)\s+Category:\s*(.+)",title,re.I|re.S)
    if not match:return title,location,department
    role,loc,category=(part.strip() for part in match.groups())
    if not role or not loc or not category or len(loc)>300 or len(category)>150:return title,location,department
    return role,location or loc,department or category

def normalize(job):
    j=dict(job)
    j["title"],j["location"],j["department"]=split_labeled_title(j.get("title"),j.get("location"),j.get("department"))
    loc=j.get("location") or ""
    if not isinstance(loc,str):loc=""
    # Strip leaked serialized schema.org country objects without guessing unknown fields.
    loc=re.sub(r",?\s*\{[^{}]*['\"]@type['\"]\s*:\s*['\"]Country['\"][^{}]*\}", "", loc)
    parts=[p.strip() for p in loc.split(",") if p.strip() and p.strip().lower() not in ("undefined","null","none")]
    country_codes={"IN":"India","US":"United States","GB":"United Kingdom","UK":"United Kingdom","SE":"Sweden","DE":"Germany","FR":"France","CA":"Canada","AU":"Australia","SG":"Singapore","CN":"China","JP":"Japan","NL":"Netherlands","IE":"Ireland"}
    if parts and parts[-1].upper() in country_codes and len(parts[-1])==2:parts[-1]=country_codes[parts[-1].upper()]
    loc=", ".join(parts)
    j["location"]=loc
    employment=j.get("employment_type")
    if isinstance(employment,str):
        key=re.sub(r"[^a-z]","",employment.lower())
        types={"fulltime":"Full-time","parttime":"Part-time","intern":"Internship","internship":"Internship","contract":"Contract","contractor":"Contract","temporary":"Temporary","fixedterm":"Temporary","apprentice":"Apprenticeship","apprenticeship":"Apprenticeship"}
        j["employment_type"]=types.get(key,employment.strip())
    city=next((name for name,aliases in CITIES.items() if any(word(loc,x) for x in aliases)),"")
    # Short country codes are recognized only as standalone uppercase labels.
    country=next((name for name,aliases in COUNTRIES.items() if any((x.upper() in re.split(r"[,;/\s]+",loc) if len(x)<=2 else word(loc,x)) for x in aliases)),"")
    if city and city not in ("Hyderabad","Delhi") and not country:country="India"
    if city and country and country!="India":city=""
    j["city"]=city
    j["country"]=country
    j["location_search"]=" ".join([loc,city,country]+list(CITIES.get(city,())))
    if not j.get("work_mode") or j["work_mode"]=="Unknown":
        j["work_mode"]=next((m for m in ("Remote","Hybrid","On-site") if word(loc,m)),"Unknown")
    return j
def explicitly_paid(j):
    return bool(j.get("paid") is True)
def eligible_batch(j,year):
    return year in (j.get("graduation_batches") or [])
def is_offcampus(j):
    return bool(j.get("off_campus") is True)
def posted_today(j,now):
    return j.get("posted_at")==now.date().isoformat() and j.get("posted_date_verified") is True
