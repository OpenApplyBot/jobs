"""Company-specific public listing adapter for Northrop Grumman."""
from .eightfold import scrape as _scrape
COMPANY_NAME="Northrop Grumman"
OFFICIAL_DOMAIN="northropgrumman.com"
CAREERS_URL="https://jobs.northropgrumman.com/careers?start=0&pid=1340075630689&sort_by=timestamp"
CSV_RANK=371
def scrape(token=None):
    return _scrape(CAREERS_URL,"ngc.com",COMPANY_NAME)
