#!/usr/bin/env python3
"""Audit dormant employer wrappers, activate only those returning acceptable public jobs."""
import argparse
import ast
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import redirect_stdout
import importlib
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"backend"))
sys.path.insert(0,str(ROOT/"scripts"))
from scrape_static import MANIFEST, project, stamp, atomic

def candidates():
    active=json.loads(MANIFEST.read_text())
    domains={x["official_domain"].lower() for x in active}
    modules={x["module"] for x in active}
    slugs={x["slug"] for x in active}
    result=[]
    for path in sorted(MANIFEST.parent.glob("*.py")):
        if path.name in modules:continue
        tree=ast.parse(path.read_text())
        values={}
        for item in tree.body:
            if isinstance(item,ast.Assign) and isinstance(item.value,ast.Constant):
                for target in item.targets:
                    if isinstance(target,ast.Name):values[target.id]=item.value.value
        name,url,domain=(values.get(k) for k in ("COMPANY_NAME","CAREERS_URL","OFFICIAL_DOMAIN"))
        if not all(isinstance(x,str) and x for x in (name,url,domain)):continue
        domain=domain.lower().removeprefix("www.")
        if domain in domains or not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}",domain):continue
        u=urlsplit(url)
        if u.scheme!="https" or u.username or u.password:continue
        slug=re.sub(r"[^a-z0-9]+","_",domain).strip("_")
        if slug in slugs:continue
        result.append(dict(rank=values.get("CSV_RANK") or 99999,company_name=name,slug=slug,module=path.name,official_careers_url=url,official_domain=domain,verification_status="Unverified candidate"))
        domains.add(domain);slugs.add(slug)
    return sorted(result,key=lambda x:(x["rank"],x["slug"]))

def child(module):
    if not re.fullmatch(r"[a-zA-Z0-9_]+\.py",module):raise ValueError("Invalid module")
    if module not in {x["module"] for x in candidates()}:raise ValueError("Not a dormant employer candidate")
    with redirect_stdout(sys.stderr):
        rows=importlib.import_module("app.scrapers."+Path(module).stem).scrape()
    print(json.dumps(rows,default=str))

def validate(source,timeout):
    try:
        p=subprocess.run([sys.executable,__file__,"--child",source["module"]],capture_output=True,timeout=timeout,check=True)
        rows=json.loads(p.stdout)
        accepted={j["id"] for row in rows if (j:=project(row,source,stamp()))}
        return source,len(accepted),"ok" if accepted else "no_valid_jobs"
    except subprocess.TimeoutExpired:return source,0,"timeout"
    except (subprocess.CalledProcessError,ValueError,TypeError):return source,0,"failed"

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list",action="store_true",help="List candidates without network requests")
    parser.add_argument("--activate",action="store_true",help="Append only successful sources to the local tracked manifest")
    parser.add_argument("--workers",type=int,choices=range(1,5),default=3)
    parser.add_argument("--timeout",type=int,default=180)
    parser.add_argument("--limit",type=int,default=0,help="0 = all dormant wrappers")
    parser.add_argument("--child",help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.child:return child(args.child)
    if not 10<=args.timeout<=1800 or args.limit<0:parser.error("Invalid timeout or limit")
    sources=candidates()
    if args.limit:sources=sources[:args.limit]
    print(f"{len(sources)} dormant employer candidates",flush=True)
    if args.list:
        for s in sources:print(s["company_name"],s["official_careers_url"])
        return
    results=[];passed=[]
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for future in as_completed([pool.submit(validate,s,args.timeout) for s in sources]):
            source,count,status=future.result()
            results.append({"source":source["slug"],"status":status,"count":count})
            print(f"[{len(results)}/{len(sources)}] {source['company_name']}: {status} ({count})",flush=True)
            if count:
                source["verification_status"]="Passed local live scrape test ("+stamp()[:10]+")"
                passed.append(source)
    report=Path.home()/".local/share/openapplybot/source-expansion-report.json"
    atomic(report,{"checked":len(sources),"passed":len(passed),"results":results})
    if args.activate and passed:
        active=json.loads(MANIFEST.read_text())
        domains={s["official_domain"].lower() for s in active}
        slugs={s["slug"] for s in active}
        added=[s for s in passed if s["official_domain"] not in domains and s["slug"] not in slugs]
        atomic(MANIFEST,active+sorted(added,key=lambda x:(x["rank"],x["slug"])))
        print(f"Activated {len(added)} employers locally. No push or deploy.")
    print(f"Report: {report}")
if __name__=="__main__":main()
