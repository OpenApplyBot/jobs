"""Slice's public Kula board has generic Apply Now anchors, not job-title anchors."""
from urllib.parse import urljoin,urlsplit
from html.parser import HTMLParser
import re
import time
from .common import get,normalize,clean

COMPANY_NAME="Slice"
CAREERS_URL="https://careers.kula.ai/slice"
OFFICIAL_DOMAIN="sliceit.com"
CSV_RANK=239

class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links=[]
        self.heading=False
        self.parts=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=="a" and a.get("href"):self.links.append(a["href"])
        if tag=="h1" and not self.parts:self.heading=True
    def handle_endtag(self,tag):
        if tag=="h1":self.heading=False
    def handle_data(self,data):
        if self.heading:self.parts.append(data)

def job_links(html):
    parser=Parser();parser.feed(html)
    links={}
    for href in parser.links:
        url=urljoin(CAREERS_URL,href)
        parsed=urlsplit(url)
        match=re.fullmatch(r"/slice/(\d+)-[^/]+/?",parsed.path)
        if parsed.scheme=="https" and parsed.hostname=="careers.kula.ai" and match:
            links.setdefault(match.group(1),f"https://careers.kula.ai{parsed.path}")
    return links

def scrape(token=None):
    # Never follow arbitrary tenants or application-form URLs.
    board=get(CAREERS_URL)
    out=[]
    for ident,url in job_links(board.text).items():
        try:
            response=get(url)
        except Exception as exc:
            if getattr(getattr(exc,"response",None),"status_code",None)==429:raise
            continue
        if urlsplit(response.url).hostname!="careers.kula.ai" or not re.fullmatch(r"/slice/\d+-[^/]+/?",urlsplit(response.url).path):continue
        parser=Parser();parser.feed(response.text)
        title=clean(" ".join(parser.parts))
        if title:
            row=normalize(ident,title,url,company=COMPANY_NAME,apply_url=url)
            if row:out.append(row)
        time.sleep(.5)
    return out
