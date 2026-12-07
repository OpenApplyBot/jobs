"""Company-specific public listing adapter for PTC."""
from .eightfold import scrape as _scrape
COMPANY_NAME="PTC"
OFFICIAL_DOMAIN="ptc.com"
CAREERS_URL="https://careers.ptc.com/careers?domain=ptc.com"
CSV_RANK=424
def scrape(token=None):
    return _scrape(CAREERS_URL,"ptc.com",COMPANY_NAME)
