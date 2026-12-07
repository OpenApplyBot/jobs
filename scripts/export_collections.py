"""Generate useful real-only distribution lists on every local publication."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"site"))
from job_classification import is_internship
import re
import heapq
from urllib.parse import quote

ORIGIN="https://openapplybot.pages.dev"
def md(value):
    return re.sub(r"[\r\n]+"," ",str(value or "Not specified")).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("|","\\|").replace("[","\\[").replace("]","\\]").replace("*","\\*").replace("_","\\_")

def generate(data, jobs, timestamp):
    out=data/"collections"
    out.mkdir(parents=True,exist_ok=True)
    groups=[
        ("internships","Internships",is_internship,"/internships/"),
        ("india","Jobs in India",lambda j:"india" in j.get("location","").lower(),"/jobs/india/"),
        ("remote","Remote jobs",lambda j:j.get("work_mode")=="Remote","/jobs/remote/"),
        ("entry-level","Entry-level jobs",lambda j:j.get("level")=="Entry level","/jobs/entry-level/"),
        ("engineering","Software engineering jobs",lambda j:"software engineer" in j["title"].lower(),"/roles/software-engineering/"),
    ]
    heaps={slug:[] for slug,_,_,_ in groups}
    counts={slug:0 for slug,_,_,_ in groups}
    interns=[];recent_heap=[]
    def keep(heap,limit,key,sequence,row):
        item=(key or "",-sequence,row)
        if len(heap)<limit:heapq.heappush(heap,item)
        elif item[:2]>heap[0][:2]:heapq.heapreplace(heap,item)
    def ordered(heap):
        return [item[2] for item in sorted(heap,reverse=True)]
    for i,j in enumerate(jobs):
        if j.get("demo") or not j["url"].startswith("https://"):continue
        for slug,_,predicate,_ in groups:
            if predicate(j):
                counts[slug]+=1
                keep(heaps[slug],300,j.get("first_seen"),i,j)
        if is_internship(j):keep(interns,50,j.get("posted_at"),i,j)
        keep(recent_heap,10,j.get("first_seen"),i,j)
    for slug,title,predicate,path in groups:
        rows=ordered(heaps[slug])
        lines=[f"# {title}", "", f"Snapshot: {timestamp}. {counts[slug]} recently observed listings. [Search on OpenApplyBot]({ORIGIN+path if path != '/roles/software-engineering/' or counts[slug]>=5 else ORIGIN+'/?q=software+engineer'})", "", "Availability and eligibility must be checked on the original career page.", "", "| Role | Company | Location | Official listing |", "|---|---|---|---|"]
        for j in rows[:300]:
            url=quote(j["url"],safe=":/?&=%#;+@!,$~")
            lines.append(f"| {md(j['title'])} | {md(j['company'])} | {md(j.get('location'))} | [Apply]({url}) |")
        if not rows: lines.append("\nNo matching recent listings in this snapshot.")
        (out/(slug+".md")).write_text("\n".join(lines)+"\n",encoding="utf-8")
    fresh_interns=ordered(interns)
    (out/"top-50-internships.md").write_text("# Latest internships\n\n"+timestamp+"\n\n"+"\n".join("- "+md(j["title"])+" — "+md(j["company"])+" · "+md(j.get("location"))+" · [Official listing]("+quote(j["url"],safe=":/?&=%#;+@!,$~")+")" for j in fresh_interns)+"\n\n"+ORIGIN+"/internships/latest/\n",encoding="utf-8")
    recent=ordered(recent_heap)
    (out/"digest.txt").write_text("OpenApplyBot — latest observed opportunities\n"+timestamp+"\n\n"+"\n\n".join(j["title"]+" — "+j["company"]+"\n"+j["url"] for j in recent)+"\n\n"+ORIGIN+"/\n",encoding="utf-8")
