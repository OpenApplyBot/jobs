"""Google JobPosting markup for manually authorized and verified records only."""
from datetime import date, datetime, timezone
import re

def verified_schema(job, details, now):
    if job.get("demo") or not isinstance(details,dict) or details.get("redistribution_allowed") is not True:
        return None
    if details.get("source_url") != job.get("url") or details.get("datePosted") != job.get("posted_at"):
        return None
    description=details.get("description")
    address=details.get("address")
    if not isinstance(description,str) or len(description.strip())<100 or not isinstance(address,dict):
        return None
    if not isinstance(address.get("addressCountry"),str) or not re.fullmatch(r"[A-Z]{2}",address["addressCountry"]) or not isinstance(address.get("addressLocality"),str) or not address["addressLocality"].strip():
        return None
    try:
        if date.fromisoformat(details["datePosted"])>now.date():
            return None
        valid=details.get("validThrough")
        if valid and datetime.fromisoformat(valid.replace("Z","+00:00")).astimezone(timezone.utc)<=now:
            return None
    except (ValueError,TypeError,KeyError,AttributeError):
        return None
    addr={"@type":"PostalAddress","addressCountry":address["addressCountry"],"addressLocality":address["addressLocality"]}
    if isinstance(address.get("addressRegion"),str) and address["addressRegion"]: addr["addressRegion"]=address["addressRegion"]
    result={"@context":"https://schema.org","@type":"JobPosting","title":job["title"],"description":description.strip(),"datePosted":details["datePosted"],"hiringOrganization":{"@type":"Organization","name":job["company"]},"jobLocation":{"@type":"Place","address":addr},"identifier":{"@type":"PropertyValue","name":job["company"],"value":job["id"]},"url":job["url"]}
    if valid: result["validThrough"]=valid
    return result


def verified_expired(job, details, now):
    """A known, authorized deadline is evidence to stop publishing this listing."""
    if not isinstance(details,dict) or details.get("redistribution_allowed") is not True or details.get("source_url") != job.get("url"):
        return False
    try:
        valid=details.get("validThrough")
        if not valid: return False
        expiry=datetime.fromisoformat(valid.replace("Z","+00:00"))
        return expiry.tzinfo is not None and expiry<=now
    except (TypeError,ValueError,AttributeError):
        return False
