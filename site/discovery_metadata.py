"""Catalog facets from explicit source metadata and conservative classification."""
from collections import Counter
from functools import lru_cache
import re
import pycountry

ALIASES={"usa":"United States","u.s.":"United States","uk":"United Kingdom","u.k.":"United Kingdom","uae":"United Arab Emirates","south korea":"Korea, Republic of","russia":"Russian Federation","vietnam":"Viet Nam","czech republic":"Czechia"}
INDIAN_CITIES={"pune":("Pune","Maharashtra"),"mumbai":("Mumbai","Maharashtra"),"bombay":("Mumbai","Maharashtra"),"bengaluru":("Bengaluru","Karnataka"),"bangalore":("Bengaluru","Karnataka"),"hyderabad":("Hyderabad","Telangana"),"chennai":("Chennai","Tamil Nadu"),"noida":("Noida","Uttar Pradesh"),"gurugram":("Gurugram","Haryana"),"gurgaon":("Gurugram","Haryana"),"kolkata":("Kolkata","West Bengal"),"ahmedabad":("Ahmedabad","Gujarat")}
INVALID={"remote","hybrid","on-site","onsite","unknown","not specified","multiple locations","worldwide","global","anywhere","n/a","none","null","undefined"}
def clean(value):
    return re.sub(r"\s+"," ",value).strip() if isinstance(value,str) else ""
@lru_cache(maxsize=4096)
def country_info(value):
    value=clean(value)
    if not value:return None
    if len(value)<=3 and not value.isupper() and value.casefold() not in ALIASES:return None
    try:return pycountry.countries.lookup(ALIASES.get(value.casefold(),value))
    except LookupError:return None
@lru_cache(maxsize=8192)
def state_name(value,code):
    value=clean(value)
    if not value or not code:return ""
    direct=pycountry.subdivisions.get(code=code+"-"+value.upper())
    if direct:return direct.name
    choices=pycountry.subdivisions.get(country_code=code) or []
    return next((s.name for s in choices if s.name.casefold()==value.casefold()),"")
def location_choices(row):
    out=set()
    def add(kind,value):
        value=clean(value)
        if value and len(value)<=120 and value.casefold() not in INVALID and not re.search(r"[{}<>]",value):out.add(kind+"|"+value)
    def add_country(value):
        c=country_info(clean(value))
        if c:add("Country",c.name)
        return c
    addresses=row.get("addresses")
    for addr in [row.get("address"),*(addresses if isinstance(addresses,list) else [])]:
        if not isinstance(addr,dict):continue
        c=add_country(addr.get("addressCountry"))
        region=clean(addr.get("addressRegion"))
        add("State / region",state_name(region,c.alpha_2 if c else "") or region)
        add("City",addr.get("addressLocality"))
    for raw in re.split(r"[;\n]+",clean(row.get("location"))):
        parts=[clean(x) for x in raw.split(",") if clean(x) and clean(x).casefold() not in INVALID]
        if not parts:continue
        c=country_info(parts[-1])
        if c:
            add_country(parts.pop())
            if not parts:continue
            region=state_name(parts[-1],c.alpha_2)
            if region:add("State / region",region);parts.pop()
            if len(parts)==1 and not country_info(parts[0]):
                known=INDIAN_CITIES.get(parts[0].casefold()) if c.alpha_2=="IN" else None
                add("City",known[0] if known else parts[0])
                if known:add("State / region",known[1])
        elif len(parts)==1 and parts[0].casefold() in INDIAN_CITIES:
            city,state=INDIAN_CITIES[parts[0].casefold()]
            add("City",city);add("State / region",state);add("Country","India")
    add_country(row.get("country"))
    add("City",row.get("city"))
    order={"Country":0,"State / region":1,"City":2}
    return sorted(out,key=lambda v:(order[v.split("|")[0]],v.casefold()))
RULES=[
("Data & AI",r"data scien|data analy|data engineer|machine learning|artificial intelligence|\bai\b|business intelligence|analytics"),
("Software & IT",r"software|\bdevops\b|\bsre\b|frontend|backend|full.stack|cyber.?security|information technology|\bit support\b|cloud|programmer|developer"),
("Product & Design",r"product manag|product design|\bux\b|\bui\b|designer|user experience"),
("Sales & Business Development",r"sales|business development|account executive|commercial|account manager"),
("Marketing & Communications",r"marketing|communications|public relations|advertising|brand"),
("Finance & Accounting",r"finance|accounting|accountant|audit|tax|treasury|financial|banking"),
("People & HR",r"human resources|\bhr\b|recruit|talent acquisition|people operations"),
("Healthcare & Life Sciences",r"healthcare|clinical|pharma|medical|nurse|physician|biotech|scientist|patient"),
("Operations & Supply Chain",r"operations|logistics|supply chain|procurement|warehouse|purchasing"),
("Customer Support & Service",r"customer|support specialist|service representative|help desk"),
("Legal & Compliance",r"legal|compliance|regulatory|attorney|counsel"),
("Education & Research",r"education|teacher|professor|research|academic|training"),
("Engineering & Manufacturing",r"engineering|engineer|manufactur|production|mechanical|electrical|civil|quality assurance|technician"),
("Retail & Hospitality",r"retail|hospitality|restaurant|store|hotel|cashier"),
("Administration & Management",r"administrat|office|executive assistant|management|coordinator")]
def job_category(row):
    for value in (clean(row.get("title")),clean(row.get("department"))):
        for label,pattern in RULES:
            if re.search(pattern,value,re.I):return label
    return "Other / unclassified"
def catalog_facets(rows,manifest):
    companies=Counter(j["company"] for j in rows)
    monitored={clean(s.get("company_name")) for s in manifest if clean(s.get("company_name"))}
    def counts(key,default=""):
        return dict(sorted(Counter(j.get(key) or default for j in rows).items(),key=lambda x:x[0].casefold()))
    geo=Counter(v for j in rows for v in set(j.get("location_choices",[])))
    batches=Counter(str(v) for j in rows for v in set(j.get("graduation_batches") or []))
    order={"Country":0,"State / region":1,"City":2}
    maps={"company":{v:companies[v] for v in sorted(monitored|set(companies),key=str.casefold)},"employment_type":counts("employment_type","Unknown"),"category":counts("category","Other / unclassified"),"level":counts("level","Unknown"),"work_mode":counts("work_mode","Unknown"),"location_choices":dict(sorted(geo.items(),key=lambda x:(order.get(x[0].split("|")[0],3),x[0].casefold()))),"graduation_batches":dict(sorted(batches.items()))}
    return {**{k:list(v) for k,v in maps.items()},"counts":maps}
