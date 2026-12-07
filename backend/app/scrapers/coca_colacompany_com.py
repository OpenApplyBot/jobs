"""Company-specific public listing adapter for Coca-Cola."""
from .workday import scrape as _scrape
COMPANY_NAME="Coca-Cola"
OFFICIAL_DOMAIN="coca-colacompany.com"
CAREERS_URL="https://coke.wd1.myworkdayjobs.com/coca-cola-careers"
CSV_RANK=411
def scrape(token=None):
    return _scrape(CAREERS_URL)
