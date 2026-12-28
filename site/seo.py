"""Generate canonical search discovery artifacts from actual built HTML."""
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
import json
import re
from xml.etree import ElementTree as ET
NS="http://www.sitemaps.org/schemas/sitemap/0.9"
KEY="92b485d1a39c47fa8b4e1a21d4b7c065"
def xml(root,rows,child):
    node=ET.Element(root,xmlns=NS)
    for url,modified in rows:
        item=ET.SubElement(node,child)
        ET.SubElement(item,"loc").text=url
        if modified: ET.SubElement(item,"lastmod").text=modified
    return '<?xml version="1.0" encoding="UTF-8"?>\n'+ET.tostring(node,encoding="unicode")+"\n"
def group(path):
    if re.fullmatch(r"/jobs/[0-9a-f]{24}/",path):return "jobs"
    if path.startswith("/jobs/companies/") and path!="/jobs/companies/":return "companies"
    if path in ("/jobs/","/jobs/companies/","/jobs/tools/","/jobs/insights/","/jobs/data/","/jobs/alerts/","/jobs/explore/","/jobs/students/"):return "pages"
    if path.startswith("/jobs/"):return "collections"
    return "pages"
def date(value):
    try:return datetime.fromisoformat(value.replace("Z","+00:00")).date().isoformat()
    except (TypeError,ValueError,AttributeError):return None
def md(value):
    return str(value or "Not specified").replace("\n"," ").replace("\r"," ").replace("[","\\[").replace("]","\\]").replace("<","&lt;").replace(">","&gt;")
def generate(write,out,origin,paths,jobs,generated_at,metadata):
    paths=sorted(set(paths))
    known=set(paths)
    by_id={j["id"]:j for j in jobs}
    groups=defaultdict(list)
    fingerprints={}
    for path in paths:
        if not path.startswith("/") or not path.endswith("/"):raise ValueError("Noncanonical path "+path)
        file=out/path.strip("/")/"index.html"
        content=file.read_bytes()
        if b'content="noindex' in content:raise ValueError("Noindex URL in sitemap "+path)
        url=origin+path
        modified=date(by_id[path.split("/")[2]].get("last_seen")) if group(path)=="jobs" else None
        groups[group(path)].append((url,modified))
        fingerprints[url]=sha256(content).hexdigest()
    children=[]
    for category,rows in sorted(groups.items()):
        for offset in range(0,len(rows),5000):
            name=f"sitemap-{category}-{offset//5000+1}.xml"
            write(name,xml("urlset",rows[offset:offset+5000],"url"))
            children.append((origin+"/"+name,None))
    write("sitemap.xml",xml("sitemapindex",children,"sitemap"))
    write("sitemap.txt","\n".join(origin+p for p in paths)+"\n")
    write("robots.txt",f"User-agent: *\nAllow: /\n\nSitemap: {origin}/sitemap.xml\n")
    write(KEY+".txt",KEY)
    write("data/indexnow-manifest.json",json.dumps({"origin":origin,"key":KEY,"urls":fingerprints},sort_keys=True,separators=(",",":")))
    sections=[("Discover jobs","/jobs/"),("Internships","/jobs/internships/"),("Companies","/jobs/companies/"),("Explore collections","/jobs/explore/"),("Job directory","/jobs/job-directory/"),("Hiring insights","/jobs/insights/"),("Career tools","/jobs/tools/"),("Data and methodology","/jobs/data/"),("About","/about/"),("Press and brand kit","/press/")]
    lines=["# OpenApplyBot",""," > Independent discovery of recently observed public employer vacancies. Always check the official employer listing for availability and eligibility.".strip(),"",f"Snapshot: {generated_at or 'Not yet published'}. {len(jobs):,} recently observed records. Discovery date is not posting date.","","## Main resources"]
    for name,path in sections:
        if path in known:lines.append(f"- [{name}]({origin+path}): {md(metadata[path]['description'])}")
    overview="\n".join(lines+["","## Maintainer","Om Khalane (OM KHALANE)","GitHub: https://github.com/omkhalane/","Project: https://github.com/OpenApplyBot/jobs","","## Contact","openapplybot@gmail.com","om.khalane.dev@gmail.com"])
    lines+=["","## Machine-readable resources",f"- [Site overview in Markdown]({origin}/markdown/overview.md)",f"- [Job collections in Markdown]({origin}/markdown/collections.md)",f"- [RSS feed]({origin}/feed.xml)",f"- [Public dataset index]({origin}/data/index.json)",f"- [Sitemap index]({origin}/sitemap.xml)","","## Limitations","Vacancies can expire. Missing salary, experience and visa information are not evidence of eligibility. Demo records and private browser storage are excluded. Respect employer terms before reuse; no general redistribution license is granted."]
    write("llms.txt","\n".join(lines)+"\n")
    write("markdown/overview.md",overview+"\n")
    collections=["# Public job collections","","Only real observed listings; links reflect the current static build.",""]
    for p in paths:
        if group(p) in ("collections","companies") and not p.startswith("/jobs/job-directory/"):
            collections.append(f"- [{md(metadata[p]['title'])}]({origin+p}) — {md(metadata[p]['description'])}")
    write("markdown/collections.md","\n".join(collections)+"\n")
    write("llms-full.txt",overview+"\n\n"+"\n".join(collections)+"\n\n## Data access\n"+origin+"/data/index.json\n")
    write("data/seo-report.json",json.dumps({"indexable_urls":len(paths),"groups":{k:len(v) for k,v in groups.items()},"sitemaps":len(children),"job_records":len(jobs),"snapshot":generated_at},indent=2))
