"""Company-specific public listing adapter for Sony."""
from .workday import scrape as _scrape
COMPANY_NAME="Sony"
OFFICIAL_DOMAIN="sony.com"
CAREERS_URL="https://sonyglobal.wd1.myworkdayjobs.com/SonyGlobalCareers"
CSV_RANK=18
def scrape(token=None):
    return _scrape(CAREERS_URL)
