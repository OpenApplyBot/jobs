"""Rapid7's public paginated job table, not its marketing landing page."""
import os
import re
import time
from html.parser import HTMLParser
from urllib.parse import urljoin,urlsplit
from .common import get,normalize,clean

COMPANY_NAME="Rapid7"
OFFICIAL_DOMAIN="rapid7.com"
CAREERS_URL="https://careers.rapid7.com/jobs/search"
CSV_RANK=461
MAX_PAGES=max(1,min(100,int(os.getenv("RAPID7_MAX_PAGES","40"))))
JOB_PATH=re.compile(r"/jobs/[^/]+-([a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12})/?$",re.I)

class TableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows=[];self.cells=None;self.cell=None;self.link=None;self.links=[];self.anchor=None
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=="tr":self.cells=[];self.link=None
        if tag in ("td","th") and self.cells is not None:self.cell=[]
        if tag=="a" and attrs.get("href"):
            self.anchor=[attrs["href"],[]]
    def handle_data(self,data):
        if self.cell is not None:self.cell.append(data)
        if self.anchor is not None:self.anchor[1].append(data)
    def handle_endtag(self,tag):
        if tag=="a" and self.anchor is not None:
            href,parts=self.anchor
            title=clean(" ".join(parts))
            target=urljoin(CAREERS_URL,href)
            parsed=urlsplit(target)
            if parsed.scheme=="https" and parsed.hostname=="careers.rapid7.com" and JOB_PATH.fullmatch(parsed.path) and title and title.lower() not in {"apply","apply now","view job","read more","learn more"}:
                link=(f"https://careers.rapid7.com{parsed.path}",title)
                self.links.append(link)
                if self.cells is not None:self.link=link
            self.anchor=None
        if tag in ("td","th") and self.cell is not None:
            self.cells.append(clean(" ".join(self.cell)) or "");self.cell=None
        if tag=="tr" and self.cells is not None:
            if self.link:self.rows.append((self.link,self.cells))
            self.cells=None;self.link=None

def parse_page(html):
    parser=TableParser();parser.feed(html)
    out={}
    for (url,title),cells in parser.rows:
        ident=JOB_PATH.fullmatch(urlsplit(url).path).group(1)
        # Title, requisition ID, department, location, workplace type.
        dept=cells[2] if len(cells)>2 else None
        loc=cells[3] if len(cells)>3 else None
        item=normalize(ident,title,url,loc,dept,company=COMPANY_NAME)
        if item:out[ident]=item
    for url,title in parser.links:
        ident=JOB_PATH.fullmatch(urlsplit(url).path).group(1)
        if ident not in out:
            item=normalize(ident,title,url,company=COMPANY_NAME)
            if item:out[ident]=item
    return out

def scrape(token=None):
    out={}
    for page in range(1,MAX_PAGES+1):
        if page>1:time.sleep(1)
        response=get(CAREERS_URL,params={"page":page,"query":""})
        rows=parse_page(response.text)
        if not rows:break
        if not set(rows)-set(out):break
        out.update(rows)
        print(f"[Rapid7] Page {page}: {len(out)} jobs",flush=True)
    return list(out.values())
