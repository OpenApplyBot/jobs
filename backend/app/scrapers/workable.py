"""Use the employer's full public widget feed instead of a 100-result search cap."""
from urllib.parse import quote
from .common import get, normalize
def scrape(token):
    token=quote(str(token).strip(),safe="")
    if not token:raise ValueError("Workable board token required")
    data=get(f"https://apply.workable.com/api/v1/widget/accounts/{token}",params={"details":"true"}).json()
    rows=data.get("jobs",data.get("results")) if isinstance(data,dict) else data
    if not isinstance(rows,list):raise ValueError("Unexpected Workable feed")
    out=[]
    for j in rows:
        if not isinstance(j,dict):continue
        location=j.get("location")
        loc=location.get("location_str") if isinstance(location,dict) else location
        if not loc:loc=", ".join(str(j[k]) for k in ("city","state","country") if isinstance(j.get(k),str))
        x=normalize(j.get("shortcode") or j.get("id"),j.get("title"),j.get("url") or j.get("application_url"),loc,j.get("department"),j.get("employment_type"),j.get("description"),j.get("published_on"),raw_payload=j,apply_url=j.get("application_url"))
        if x:out.append(x)
    return out
