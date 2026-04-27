"""
job_scraper.py — Scrapes job listings from multiple free sources.

Sources:
  1. RemoteOK         — free JSON API, no key needed
  2. Indeed           — HTML scraping with BeautifulSoup
  3. LinkedIn         — HTML scraping (basic, public listings only)
  4. Wellfound        — HTML scraping (startup jobs)
  5. Himalayas.app    — free API, no key needed
  6. JobsPikr-style   — via Google cache fallback
"""

import hashlib
import logging
import time
import re
import requests
from bs4 import BeautifulSoup
from config import JOB_TITLES, TARGET_LOCATIONS, JOBS_PER_QUERY

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def make_job_id(title: str, company: str, url: str) -> str:
    """Stable hash ID for deduplication."""
    raw = f"{title.lower().strip()}|{company.lower().strip()}|{url}"
    return hashlib.md5(raw.encode()).hexdigest()


def score_job(title: str, description: str, target_titles: list[str]) -> int:
    """
    Score 0–100 based on relevance.
    Higher = better match.
    """
    score = 0
    text = (title + " " + description).lower()

    # Title match
    for t in target_titles:
        if t.lower() in title.lower():
            score += 40
            break

    # Keyword presence
    keywords = {
        "product": 8, "analytics": 6, "analyst": 6,
        "manager": 4, "growth": 5, "metrics": 5,
        "sql": 4, "python": 4, "a/b": 5, "roadmap": 5,
        "agile": 3, "scrum": 3, "kpi": 4, "okr": 4,
        "user research": 6, "data": 4, "dashboard": 3,
        "startup": 3, "saas": 5, "b2b": 3, "b2c": 3,
    }
    for kw, pts in keywords.items():
        if kw in text:
            score += pts

    # Penalty keywords
    penalties = ["senior", "lead", "head of", "director", "vp ", "10+ years", "8+ years"]
    for p in penalties:
        if p in text:
            score -= 20

    return max(0, min(score, 100))


# ──────────────────────────────────────────────
# SOURCE 1: RemoteOK (free JSON API)
# ──────────────────────────────────────────────
def scrape_remoteok(titles: list[str]) -> list[dict]:
    """RemoteOK has a public JSON API — completely free, no auth."""
    jobs = []
    url = "https://remoteok.com/api"
    try:
        resp = requests.get(url, headers={**HEADERS, "Accept": "application/json"}, timeout=15)
        data = resp.json()
        # First element is a legal notice dict, skip it
        listings = [item for item in data if isinstance(item, dict) and "position" in item]
        for item in listings:
            position = item.get("position", "")
            if not any(t.lower() in position.lower() for t in titles):
                continue
            job = {
                "job_id":      make_job_id(position, item.get("company", ""), item.get("url", "")),
                "title":       position,
                "company":     item.get("company", "Unknown"),
                "location":    "Remote",
                "url":         item.get("url", f"https://remoteok.com/l/{item.get('id','')}"),
                "description": item.get("description", ""),
                "source":      "remoteok",
                "score":       score_job(position, item.get("description", ""), titles),
            }
            jobs.append(job)
        logger.info("RemoteOK: %d jobs found", len(jobs))
    except Exception as e:
        logger.warning("RemoteOK failed: %s", e)
    return jobs


# ──────────────────────────────────────────────
# SOURCE 2: Himalayas.app (free public API)
# ──────────────────────────────────────────────
def scrape_himalayas(titles: list[str]) -> list[dict]:
    """Himalayas is a remote-first job board with a free JSON feed."""
    jobs = []
    for title in titles:
        query = title.replace(" ", "+")
        url = f"https://himalayas.app/jobs/api?q={query}&limit={JOBS_PER_QUERY}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            data = resp.json()
            for item in data.get("jobs", []):
                role = item.get("title", "")
                company = item.get("company", {}).get("name", "Unknown")
                job_url = item.get("applicationLink", item.get("slug", ""))
                description = item.get("description", "")
                job = {
                    "job_id":      make_job_id(role, company, job_url),
                    "title":       role,
                    "company":     company,
                    "location":    "Remote",
                    "url":         job_url,
                    "description": description,
                    "source":      "himalayas",
                    "score":       score_job(role, description, titles),
                }
                jobs.append(job)
            time.sleep(1)
        except Exception as e:
            logger.warning("Himalayas failed for '%s': %s", title, e)
    logger.info("Himalayas: %d jobs found", len(jobs))
    return jobs


# ──────────────────────────────────────────────
# SOURCE 3: Indeed (HTML scraping)
# ──────────────────────────────────────────────
def scrape_indeed(titles: list[str], locations: list[str]) -> list[dict]:
    """
    Scrapes Indeed search results page.
    NOTE: Indeed has anti-bot measures. Works well on first few pages.
    For Colab / headless environments, set a real User-Agent.
    """
    jobs = []
    for title in titles:
        for loc in locations[:3]:  # limit locations to avoid rate limiting
            query = title.replace(" ", "+")
            location_param = loc.replace(" ", "+")
            url = (
                f"https://in.indeed.com/jobs"
                f"?q={query}&l={location_param}&sort=date&limit={JOBS_PER_QUERY}"
            )
            try:
                resp = requests.get(url, headers=HEADERS, timeout=15)
                soup = BeautifulSoup(resp.text, "html.parser")

                # Indeed uses multiple possible selectors — handle both
                cards = soup.select("div.job_seen_beacon") or soup.select("div.tapItem")

                for card in cards:
                    # Title
                    title_el = card.select_one("h2.jobTitle a, a.jcs-JobTitle")
                    role = title_el.get_text(strip=True) if title_el else "Unknown"

                    # Company
                    company_el = card.select_one(
                        "span.companyName, [data-testid='company-name']"
                    )
                    company = company_el.get_text(strip=True) if company_el else "Unknown"

                    # Location
                    loc_el = card.select_one(
                        "div.companyLocation, [data-testid='text-location']"
                    )
                    job_loc = loc_el.get_text(strip=True) if loc_el else loc

                    # URL
                    href = title_el["href"] if title_el and title_el.has_attr("href") else ""
                    job_url = f"https://in.indeed.com{href}" if href.startswith("/") else href

                    # Description snippet
                    desc_el = card.select_one("div.job-snippet, ul.jobCardShelfContainer")
                    description = desc_el.get_text(strip=True) if desc_el else ""

                    job = {
                        "job_id":      make_job_id(role, company, job_url),
                        "title":       role,
                        "company":     company,
                        "location":    job_loc,
                        "url":         job_url,
                        "description": description,
                        "source":      "indeed",
                        "score":       score_job(role, description, titles),
                    }
                    jobs.append(job)

                time.sleep(2)  # polite delay
            except Exception as e:
                logger.warning("Indeed failed for '%s' in '%s': %s", title, loc, e)

    logger.info("Indeed: %d jobs found", len(jobs))
    return jobs


# ──────────────────────────────────────────────
# SOURCE 4: LinkedIn (public HTML, no login needed for search)
# ──────────────────────────────────────────────
def scrape_linkedin(titles: list[str], locations: list[str]) -> list[dict]:
    """
    Scrapes LinkedIn public job search (no login required).
    LinkedIn is aggressive with rate-limiting — keep requests low.
    """
    jobs = []
    for title in titles:
        for loc in locations[:2]:
            query = title.replace(" ", "%20")
            location_param = loc.replace(" ", "%20")
            url = (
                f"https://www.linkedin.com/jobs/search/"
                f"?keywords={query}&location={location_param}"
                f"&f_TPR=r604800&sortBy=DD"   # last 7 days, sorted by date
            )
            try:
                resp = requests.get(url, headers=HEADERS, timeout=20)
                soup = BeautifulSoup(resp.text, "html.parser")

                cards = soup.select("div.base-card, li.jobs-search__results-list>li")

                for card in cards:
                    title_el  = card.select_one("h3.base-search-card__title, h3.job-search-card__title")
                    company_el = card.select_one(
                        "h4.base-search-card__subtitle, a.job-search-card__company-name"
                    )
                    loc_el     = card.select_one(
                        "span.job-search-card__location, span.base-search-card__metadata"
                    )
                    link_el    = card.select_one("a.base-card__full-link, a.job-search-card__title-link")

                    role    = title_el.get_text(strip=True)  if title_el   else "Unknown"
                    company = company_el.get_text(strip=True) if company_el else "Unknown"
                    job_loc = loc_el.get_text(strip=True)    if loc_el     else loc
                    job_url = link_el["href"]                if link_el    else ""

                    job = {
                        "job_id":      make_job_id(role, company, job_url),
                        "title":       role,
                        "company":     company,
                        "location":    job_loc,
                        "url":         job_url,
                        "description": "",   # LinkedIn needs JS for full description
                        "source":      "linkedin",
                        "score":       score_job(role, "", titles),
                    }
                    jobs.append(job)

                time.sleep(3)
            except Exception as e:
                logger.warning("LinkedIn failed for '%s': %s", title, e)

    logger.info("LinkedIn: %d jobs found", len(jobs))
    return jobs


# ──────────────────────────────────────────────
# SOURCE 5: Wellfound / AngelList (startup jobs)
# ──────────────────────────────────────────────
def scrape_wellfound(titles: list[str]) -> list[dict]:
    """Wellfound (formerly AngelList) — scrape startup job listings."""
    jobs = []
    role_map = {
        "Product Analyst":          "product-analyst",
        "Junior Product Manager":   "product-manager",
        "Associate Product Manager":"product-manager",
        "APM":                      "product-manager",
    }
    seen_slugs = set()
    for title in titles:
        slug = role_map.get(title, "product-manager")
        if slug in seen_slugs:
            continue
        seen_slugs.add(slug)
        url = f"https://wellfound.com/role/r/{slug}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=20)
            soup = BeautifulSoup(resp.text, "html.parser")

            cards = soup.select("div[class*='JobListing'], div[class*='job-listing']")
            for card in cards:
                title_el   = card.select_one("a[class*='title'], h2")
                company_el = card.select_one("a[class*='company'], span[class*='company']")
                loc_el     = card.select_one("span[class*='location']")

                role    = title_el.get_text(strip=True)   if title_el   else title
                company = company_el.get_text(strip=True) if company_el else "Unknown"
                job_loc = loc_el.get_text(strip=True)     if loc_el     else "Remote/Startup"
                job_url = "https://wellfound.com" + title_el["href"] if (
                    title_el and title_el.has_attr("href")
                ) else url

                job = {
                    "job_id":      make_job_id(role, company, job_url),
                    "title":       role,
                    "company":     company,
                    "location":    job_loc,
                    "url":         job_url,
                    "description": "",
                    "source":      "wellfound",
                    "score":       score_job(role, "", titles),
                }
                jobs.append(job)

            time.sleep(2)
        except Exception as e:
            logger.warning("Wellfound failed for '%s': %s", title, e)

    logger.info("Wellfound: %d jobs found", len(jobs))
    return jobs


# ──────────────────────────────────────────────
# MAIN ENTRY POINT
# ──────────────────────────────────────────────
def scrape_all_jobs() -> list[dict]:
    """Run all scrapers and return deduplicated job list."""
    all_jobs = []
    seen_ids = set()

    sources = [
        scrape_remoteok(JOB_TITLES),
        scrape_himalayas(JOB_TITLES),
        scrape_indeed(JOB_TITLES, TARGET_LOCATIONS),
        scrape_linkedin(JOB_TITLES, TARGET_LOCATIONS),
        scrape_wellfound(JOB_TITLES),
    ]

    for batch in sources:
        for job in batch:
            if job["job_id"] not in seen_ids:
                seen_ids.add(job["job_id"])
                all_jobs.append(job)

    all_jobs.sort(key=lambda j: j["score"], reverse=True)
    logger.info("Total unique jobs scraped: %d", len(all_jobs))
    return all_jobs


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    jobs = scrape_all_jobs()
    print(f"\n{'='*60}")
    print(f"  Found {len(jobs)} unique jobs")
    print(f"{'='*60}")
    for j in jobs[:10]:
        print(f"[{j['score']:3d}] {j['title']:<35} {j['company']:<25} {j['source']}")
