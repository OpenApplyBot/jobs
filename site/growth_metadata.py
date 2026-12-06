"""Conservative public metadata: missing evidence stays unknown."""
import re
from datetime import datetime,timezone
CITIES={"Pune":("pune","poona"),"Mumbai":("mumbai","bombay"),"Bengaluru":("bengaluru","bangalore"),"Hyderabad":("hyderabad",),"Delhi":("delhi","new delhi"),"Chennai":("chennai","madras"),"Noida":("noida",),"Gurugram":("gurugram","gurgaon"),"Kolkata":("kolkata","calcutta"),"Ahmedabad":("ahmedabad",)}
COUNTRIES={"India":("india","in"),"United States":("united states","usa","us"),"United Kingdom":("united kingdom","uk"),"Canada":("canada",),"Germany":("germany","deutschland"),"France":("france",),"Singapore":("singapore",),"Australia":("australia",)}
def word(text,term):
    return bool(re.search(r"(?<!\w)"+re.escape(term)+r"(?!\w)",text,re.I))
def normalize(job):
    j=dict(job)
    loc=j.get("location") or ""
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
