"""Generate useful real-only distribution lists on every local publication."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"site"))
from job_classification import is_internship
import re
from urllib.parse import quote

ORIGIN="https://openapplybot.pages.dev"
def md(value):
    return re.sub(r"[\r\n]+"," ",str(value or "Not specified")).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("|","\\|").replace("[","\\[").replace("]","\\]").replace("*","\\*").replace("_","\\_")

def generate(data, jobs, timestamp):
    out=data/"collections"
    out.mkdir(parents=True,exist_ok=True)
    jobs=[j for j in jobs if not j.get("demo") and j["url"].startswith("https://")]
    groups=[
        ("internships","Internships",is_internship,"/internships/"),
        ("india","Jobs in India",lambda j:"india" in j.get("location","").lower(),"/jobs/india/"),
        ("remote","Remote jobs",lambda j:j.get("work_mode")=="Remote","/jobs/remote/"),
        ("entry-level","Entry-level jobs",lambda j:j.get("level")=="Entry level","/jobs/entry-level/"),
        ("engineering","Software engineering jobs",lambda j:"software engineer" in j["title"].lower(),"/roles/software-engineering/"),
    ]
    for slug,title,predicate,path in groups:
        rows=sorted([j for j in jobs if predicate(j)],key=lambda j:j.get("first_seen") or "",reverse=True)
        lines=[f"# {title}", "", f"Snapshot: {timestamp}. {len(rows)} recently observed listings. [Search on OpenApplyBot]({ORIGIN+path if path != '/roles/software-engineering/' or len(rows)>=5 else ORIGIN+'/?q=software+engineer'})", "", "Availability and eligibility must be checked on the original career page.", "", "| Role | Company | Location | Official listing |", "|---|---|---|---|"]
        for j in rows[:300]:
            url=quote(j["url"],safe=":/?&=%#;+@!,$~")
            lines.append(f"| {md(j['title'])} | {md(j['company'])} | {md(j.get('location'))} | [Apply]({url}) |")
        if not rows: lines.append("\nNo matching recent listings in this snapshot.")
        (out/(slug+".md")).write_text("\n".join(lines)+"\n",encoding="utf-8")
    fresh_interns=sorted([j for j in jobs if is_internship(j)],key=lambda j:j.get("posted_at") or "",reverse=True)[:50]
    (out/"top-50-internships.md").write_text("# Latest internships\n\n"+timestamp+"\n\n"+"\n".join("- "+md(j["title"])+" — "+md(j["company"])+" · "+md(j.get("location"))+" · [Official listing]("+quote(j["url"],safe=":/?&=%#;+@!,$~")+")" for j in fresh_interns)+"\n\n"+ORIGIN+"/internships/latest/\n",encoding="utf-8")
    recent=sorted(jobs,key=lambda j:j.get("first_seen") or "",reverse=True)[:10]
    (out/"digest.txt").write_text("OpenApplyBot — latest observed opportunities\n"+timestamp+"\n\n"+"\n\n".join(j["title"]+" — "+j["company"]+"\n"+j["url"] for j in recent)+"\n\n"+ORIGIN+"/\n",encoding="utf-8")
