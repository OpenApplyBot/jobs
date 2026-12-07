"""xAI's former board redirects to SpaceX Super Intelligence careers."""
import re
from .greenhouse import scrape as _scrape_greenhouse
from .common import get
COMPANY_NAME = "xAI"
CAREERS_URL = "https://x.ai/careers"
BOARD_TOKEN = "xai"
OFFICIAL_DOMAIN = "x.ai"
CSV_RANK = 10

def scrape(token: str | None = None):
    if token and token.strip():
        return _scrape_greenhouse(token.strip())
    try:
        rows = _scrape_greenhouse(BOARD_TOKEN, company=COMPANY_NAME)
        if rows:
            return rows
    except Exception:
        pass
    # The official careers page links to the SpaceXSI subset of the SpaceX board.
    # Never mislabel the entire SpaceX catalog as xAI.
    page = get(CAREERS_URL)
    featured = set(re.findall(r"(?:boards|job-boards)\.greenhouse\.io/spacex/jobs/(\d+)",page.text))
    rows = _scrape_greenhouse("spacex",company=COMPANY_NAME)
    def belongs(row):
        dep = str(row.get("department") or "").strip().lower()
        return str(row.get("source_job_id")) in featured or bool(re.search(r"(?:^|,\s*)(?:si(?:\s|$|[-:])|spacexsi|space[x ]+super intelligence)",dep))
    return [row for row in rows if belongs(row)]
