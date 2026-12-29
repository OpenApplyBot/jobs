"""Prepare the offline directory supplement from BigPicture's 2023 Q4 CSV."""
import csv
import gzip
import hashlib
import io
import re
import sys
import unicodedata
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
SIZE = {"10K+": 4, "5K-10K": 3, "1K-5K": 2, "501-1K": 1}
# Never promote a hosted profile or a URL shortener as a corporate homepage.
SHARED = set("""facebook.com fb.com google.com apple.com amazon.com alibaba.com etsy.com
github.com linkedin.com bit.ly linktr.ee instagram.com calendly.com youtube.com tiktok.com
twitter.com sites.google.com whatsapp.com tinyurl.com thetopperson.com wikipedia.org
indiamart.com canva.com airbnb.com wixsite.com wordpress.com blogspot.com goo.gl
business.site weebly.com wix.com yahoo.com microsoft.com gmail.com medium.com
wa.me amazon.in forms.gle youtu.be docs.google.com t.co google.co.in lnkd.in""".split())
# Distinguish large brands from similarly named pages and regional handles.
BRANDS = dict(pair.split(":") for pair in """
google:google.com amazon:aboutamazon.com apple:apple.com microsoft:microsoft.com
tesla-motors:tesla.com meta:metacareers.com linkedin:linkedin.com walmart:walmart.com
amazon-web-services:aws.amazon.com tiktok:tiktok.com github:github.com
airbnb:airbnb.com canva:canva.com stripe:stripe.com openai:openai.com
anthropicresearch:anthropic.com vercel:vercel.com supabase:supabase.com
tracelink:tracelink.com zoho:zoho.com nvidia:nvidia.com netflix:netflix.com
tata-consultancy-services:tcs.com salesforce:salesforce.com uber-com:uber.com
swiggy-in:swiggy.com phonepe-internet:phonepe.com infosys:infosys.com
flipkart:flipkart.com wipro:wipro.com adobe:adobe.com
accenture:accenture.com samsung-electronics:samsung.com reliance:ril.com
cisco:cisco.com razorpay:razorpay.com databricks:databricks.com icici-bank:icicibank.com
hcltech:hcltech.com tech-mahindra:techmahindra.com hdfc-bank:hdfcbank.com
paytm:paytm.com cloudflare:cloudflare.com cognizant:cognizant.com zomato:zomato.com
meesho:meesho.io sap:sap.com visa:visa.com jpmorganchase:jpmorganchase.com
ibm:ibm.com paypal:paypal.com pwc:pwc.com deloitte:deloitte.com oracle:oracle.com
figma:figma.com atlassian:atlassian.com goldman-sachs:goldmansachs.com
mastercard:mastercard.com morgan-stanley:morganstanley.com spacex:spacex.com
qualcomm:qualcomm.com broadcom:broadcom.com amd:amd.com siemens:siemens.com""".split())


def identity(name):
    return "".join(c for c in unicodedata.normalize("NFKC", name).casefold() if c.isalnum())


def select(source):
    with (DATA / "employers.csv").open() as stream:
        existing = {identity(r["name"]): r["domain"] for r in csv.DictReader(stream)}
    domains = set(existing.values())
    candidates = []
    for row in source:
        if len(row) != 10:
            continue
        handle, name, domain, industry, size, kind, year, city, state, country = row
        if not handle.startswith("company/"):
            continue
        slug = handle[8:]
        brand = slug in BRANDS
        if not brand and domain not in domains and size not in SIZE:
            continue
        domain = BRANDS.get(slug, domain).lower()
        if not domain or (not brand and domain in SHARED):
            continue
        if not re.fullmatch(r"(?:[a-z0-9][a-z0-9-]*\.)+[a-z]{2,24}", domain):
            continue
        if not re.fullmatch(r"[\w.-]{1,150}", slug) or slug in (".", ".."):
            continue
        key = identity(name)
        if len(key) < 2 or len(name) > 140 or not industry or "://" in name:
            continue
        match = existing.get(key) == domain
        if not match and not brand and (key in existing or domain in domains or
                                        SIZE.get(size, 0) < 2 or not country or not city):
            continue
        # Prefer larger employers, then records with a precise location and founding year.
        score = (brand, match, SIZE.get(size, 0), bool(city), bool(year), bool(kind),
                 key == identity(slug), country == "IN")
        row[2] = domain
        candidates.append((score, key, row))
    names, sites, handles = set(), set(), set()
    with (DATA / "companies.csv.gz").open("wb") as raw, gzip.GzipFile(
            fileobj=raw, mode="wb", mtime=0) as output:
        with io.TextIOWrapper(output, encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow("handle name domain industry size type founded city state country".split())
            for _, key, row in sorted(candidates, reverse=True):
                if key in names or row[2] in sites or row[0] in handles:
                    continue
                names.add(key)
                sites.add(row[2])
                handles.add(row[0])
                writer.writerow(row)
    print(f"{len(names):,} selected companies")


if __name__ == "__main__":
    with open(sys.argv[1], "rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    if digest != "c673f1c6936c8806f0284aac352c5a765d3ea429dc9bd26ee34b3118954e4466":
        raise SystemExit("Expected BigPicture 2023 Q4 companies-2023-q4-sm.csv.gz")
    with gzip.open(sys.argv[1], "rt", encoding="utf-8") as f:
        select(csv.reader(f))
