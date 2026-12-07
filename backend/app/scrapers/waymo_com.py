"""Waymo's careers portal moved from Greenhouse to its official Clinch site."""
from .jsonld import scrape as _html_scrape
COMPANY_NAME = "Waymo"
CAREERS_URL = "https://careers.withwaymo.com/jobs/search"
OFFICIAL_DOMAIN = "waymo.com"
CSV_RANK = 62

def scrape(token: str | None = None):
    return _html_scrape(token.strip() if token and token.strip() else CAREERS_URL)
