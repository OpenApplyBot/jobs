"""Company-specific public listing adapter for Siemens Healthineers."""
from .workday import scrape as _scrape
COMPANY_NAME="Siemens Healthineers"
OFFICIAL_DOMAIN="siemens-healthineers.com"
CAREERS_URL="https://onehealthineers.wd3.myworkdayjobs.com/SHSJB"
CSV_RANK=379
def scrape(token=None):
    return _scrape(CAREERS_URL)
