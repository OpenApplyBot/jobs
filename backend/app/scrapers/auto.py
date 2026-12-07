"""Discover public ATS feeds from employer career pages without inventing board IDs."""
from html import unescape
from urllib.parse import urljoin, urlparse, urlunparse, parse_qs
from pathlib import Path
import json
import re

from .common import get
from . import greenhouse, lever, ashby, smartrecruiters, workable, recruitee, jsonld, workday, public_feeds

# Keep this list explicit: only use a board token when it was actually present in
# the employer's own page or its redirect target.
_PROVIDER_HOSTS = {
    "boards.greenhouse.io": "greenhouse",
    "job-boards.greenhouse.io": "greenhouse",
    "jobs.lever.co": "lever",
    "jobs.eu.lever.co": "lever",
    "jobs.ashbyhq.com": "ashby",
    "careers.smartrecruiters.com": "smartrecruiters",
    "jobs.smartrecruiters.com": "smartrecruiters",
    "jobs.greenhouse.io": "greenhouse",
    "apply.workable.com": "workable",
}
_FUNCTIONS = {
    "greenhouse": greenhouse,
    "lever": lever,
    "ashby": ashby,
    "smartrecruiters": smartrecruiters,
    "workable": workable,
}
_SKIP_TOKENS = {"jobs", "postings", "job", "search", "api", "application"}
_GENERIC_JOB_HOSTS = ("jobs.jobvite.com", "careers-page.com", "jobs.ultipro.com", "careers.icims.com")


def _safe_host(url):
    try:
        return (urlparse(url).hostname or "").lower()
    except (TypeError, ValueError):
        return ""



# Direct all-jobs/listing destinations, maintained separately from generated
# company wrappers so corrections do not require regenerating 500 modules.
_CONFIG_PATH = Path(__file__).with_name("direct_listing_urls.json")
try:
    _DIRECT_LISTING_CONFIG = json.loads(_CONFIG_PATH.read_text(encoding="utf-8"))
    DIRECT_LISTING_URLS = {
        str(host).lower().removeprefix("www."): str(target)
        for host, target in (_DIRECT_LISTING_CONFIG.get("urls") or {}).items()
        if isinstance(host, str) and isinstance(target, str) and target.startswith(("https://", "http://"))
    }
except (OSError, ValueError, TypeError):
    DIRECT_LISTING_URLS = {}


def _preferred_listing_url(url):
    """Use a configured direct listing destination for the source's known host."""
    host = _safe_host(url).removeprefix("www.")
    direct = DIRECT_LISTING_URLS.get(host)
    if direct:
        return direct
    # Permit a mapping keyed by a parent domain, but prefer the most specific
    # configured suffix to avoid cross-company matches.
    matches = [
        (key, target) for key, target in DIRECT_LISTING_URLS.items()
        if host.endswith("." + key) or key.endswith("." + host)
    ]
    if matches:
        matches.sort(key=lambda item: len(item[0]), reverse=True)
        return matches[0][1]
    return url


def _candidate_urls(url):
    """Yield a small, deterministic set of official careers URL fallbacks."""
    try:
        parsed = urlparse(url)
        host = parsed.hostname
        if not host or parsed.scheme not in ("http", "https"):
            return
        alternate_host = None
        if host.startswith("www."):
            alternate_host = parsed.netloc[len("www."):]
        elif not host.startswith("careers."):
            alternate_host = "www." + parsed.netloc
        paths = [parsed.path or "/", "/", "/jobs", "/careers"]
        # Preserve query parameters on the exact supplied URL: some career
        # portals require them to render the job search results.
        candidates = [(parsed.netloc, paths[0], parsed.query)]
        if alternate_host:
            candidates.append((alternate_host, paths[0], parsed.query))
        candidates.extend((parsed.netloc, path, "") for path in paths[1:])
        seen = set()
        for candidate_host, path, query in candidates:
            candidate = urlunparse((parsed.scheme, candidate_host, path, "", query, ""))
            if candidate not in seen:
                seen.add(candidate)
                yield candidate
    except (TypeError, ValueError):
        return


def _provider_targets(page_url, html):
    """Extract only ATS board identifiers explicitly linked/referenced by a page."""
    source = unescape(html or "").replace(r"\/", "/").replace(r"\u002F", "/")
    # ATS links are often embedded in script JSON instead of an href attribute.
    refs = re.findall(r'''(?:href|src|action)\s*=\s*["']([^"']+)["']''', source, re.I)
    refs.extend(re.findall(r'''https?://[^\s"'<>\\]+''', source, re.I))
    found = []
    seen = set()

    for ref in refs:
        ref = ref.replace(r"\u0026", "&").rstrip(".,);]")
        try:
            candidate = urljoin(page_url, ref)
            parsed = urlparse(candidate)
            host = (parsed.hostname or "").lower()
            path = [part for part in parsed.path.split("/") if part]
        except (TypeError, ValueError):
            continue

        feed=public_feeds.identify(candidate)
        if feed:
            key=("public_feed",feed[1])
            if key not in seen:seen.add(key);found.append(key)
            continue
        if any(host == suffix or host.endswith("." + suffix) for suffix in _GENERIC_JOB_HOSTS):
            key = ("jsonld", candidate.split("#", 1)[0])
            if key not in seen:
                seen.add(key)
                found.append(key)
            continue

        if host.endswith(".myworkdayjobs.com"):
            key = ("workday", candidate.split("#", 1)[0])
            if key not in seen:
                seen.add(key)
                found.append(key)
            continue

        if host.endswith(".recruitee.com"):
            token = host[:-len(".recruitee.com")].split(".")[-1]
            if token:
                key = ("recruitee", token)
                if key not in seen:
                    seen.add(key)
                    found.append(key)
            continue

        provider = _PROVIDER_HOSTS.get(host)
        token = None
        # Greenhouse application embeds use ?for=<board-token> instead of a
        # /<board-token>/ path. Extract that explicit token, not the "embed" path.
        if (
            provider == "greenhouse"
            and len(path) >= 2
            and path[0] == "embed"
            and path[1] in {"job_app", "job_board"}
        ):
            token = (parse_qs(parsed.query).get("for") or [None])[0]
        elif provider == "smartrecruiters" and len(path) >= 3 and path[0] == "v1" and path[1] == "companies":
            token = path[2]
        elif provider and path:
            token = path[0]
        if provider and token and token.lower() not in _SKIP_TOKENS:
            key = (provider, token)
            if key not in seen:
                seen.add(key)
                found.append(key)

    return found


def _run_targets(targets):
    for provider, token in targets:
        try:
            if provider == "public_feed":
                rows=public_feeds.scrape(token)
            elif provider == "jsonld":
                rows = jsonld.scrape(token)
            elif provider == "workday":
                rows = workday.scrape(token)
            elif provider == "recruitee":
                rows = recruitee.scrape(token)
            else:
                rows = _FUNCTIONS[provider].scrape(token)
            if rows:
                return rows
        except Exception as exc:
            if getattr(getattr(exc,"response",None),"status_code",None)==429:raise
            # One stale board link must not block other public feeds on the page.
            continue
    return []


def scrape(url, known_job_ids=None):
    """Discover an employer's public ATS feed, then use JSON-LD as a fallback.

    known_job_ids is passed through by company dispatch for incremental-capable
    provider adapters. The generic HTML/ATS discovery path never assumes an
    unverified result ordering, so it does not truncate ordinary feeds early.
    """
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid careers URL: {url!r}") from exc

    # Generated modules may still carry an old generic careers landing page.
    # Resolve it to the curated direct listing destination before any requests.
    preferred_url = _preferred_listing_url(url)
    if preferred_url != url:
        print(f"[Careers URL] Using direct listing URL: {preferred_url}", flush=True)
        url = preferred_url
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()

    if public_feeds.identify(url):return public_feeds.scrape(url)
    if host in ("boards.greenhouse.io","job-boards.greenhouse.io","jobs.greenhouse.io"):
        parts = [part for part in urlparse(url).path.split("/") if part]
        if parts and parts[0] not in _SKIP_TOKENS and parts[0] != "embed":
            return greenhouse.scrape(parts[0])
    if host in ("jobs.lever.co", "jobs.eu.lever.co"):
        parts = [part for part in urlparse(url).path.split("/") if part]
        if parts:
            return lever.scrape(parts[0], region="eu" if host=="jobs.eu.lever.co" else None)
    if host == "jobs.ashbyhq.com":
        parts = [part for part in urlparse(url).path.split("/") if part]
        if parts:
            return ashby.scrape(parts[0])
        raise ValueError("Ashby URL must include a public board token")
    if host.endswith(".myworkdayjobs.com"):
        return workday.scrape(url)
    if host.endswith(".recruitee.com"):
        return recruitee.scrape(host[:-len(".recruitee.com")].split(".")[-1])

    successful_pages = []
    attempted = set()
    # Stop early as soon as a live public ATS feed is found. If the supplied
    # careers URL is a stale 404, try a small set of official-site alternatives.
    for candidate in _candidate_urls(url):
        if candidate in attempted:
            continue
        attempted.add(candidate)
        try:
            response = get(candidate)
        except Exception as exc:
            if getattr(getattr(exc,"response",None),"status_code",None)==429:raise
            continue

        final_url = getattr(response, "url", None) or candidate
        final_host = _safe_host(final_url)
        feed=public_feeds.identify(final_url)
        if feed:
            rows=_run_targets([("public_feed",feed[1])])
            if rows:return rows
        if final_host.endswith(".myworkdayjobs.com"):
            rows = _run_targets([("workday", final_url)])
            if rows:
                return rows
        if final_host.endswith(".recruitee.com"):
            rows = _run_targets([("recruitee", final_host[:-len(".recruitee.com")].split(".")[-1])])
            if rows:
                return rows

        successful_pages.append((final_url, response.text))
        targets = _provider_targets(final_url, response.text)
        if targets:
            rows = _run_targets(targets)
            if rows:
                return rows

        # The first successful page is normally the career page. Only probe
        # alternate paths if it exposes no working feed; avoid crawling a whole
        # corporate site or guessing a vendor slug.
        if len(successful_pages) >= 3:
            break

    for page_url, html in successful_pages:
        try:
            rows = jsonld.scrape(page_url)
            if rows:
                return rows
        except Exception as exc:
            if getattr(getattr(exc,"response",None),"status_code",None)==429:raise
            continue

    return []
