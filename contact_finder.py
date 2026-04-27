"""
contact_finder.py — Finds hiring manager emails using free strategies.

Strategy (in order of confidence):
  1. Hunter.io free tier  (50/month, highest accuracy)
  2. Company website scraping (About/Team/Contact pages)
  3. Email pattern guessing  (firstname@company.com etc.)
  4. LinkedIn name scraping  (for guessing patterns)
  5. Generic HR fallback     (hr@, careers@, jobs@)
"""

import re
import time
import logging
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
from config import HUNTER_API_KEY

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0.0.0 Safari/537.36"
    )
}

# Common email patterns to try
EMAIL_PATTERNS = [
    "{first}@{domain}",
    "{first}.{last}@{domain}",
    "{first}{last}@{domain}",
    "{f}{last}@{domain}",
    "{first}_{last}@{domain}",
    "{last}@{domain}",
    "{first}.{last[0]}@{domain}",
]

# Generic fallback addresses (ordered by likelihood)
GENERIC_EMAILS = ["careers", "hr", "jobs", "hiring", "talent", "people", "recruit", "apply"]


def get_company_domain(company_name: str) -> str | None:
    """
    Try to find the company's website domain.
    Uses a Google-like search via DuckDuckGo (no API key).
    """
    query = f"{company_name} official website"
    url = f"https://html.duckduckgo.com/html/?q={requests.utils.quote(query)}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")
        results = soup.select("a.result__url")
        for r in results[:5]:
            href = r.get("href", "")
            # Skip job boards and social media
            skip = ["linkedin", "glassdoor", "indeed", "twitter", "facebook",
                    "instagram", "youtube", "wikipedia", "crunchbase"]
            if any(s in href.lower() for s in skip):
                continue
            # Extract domain
            try:
                parsed = urlparse("https://" + href if not href.startswith("http") else href)
                domain = parsed.netloc.lstrip("www.")
                if domain and "." in domain:
                    return domain
            except Exception:
                continue
    except Exception as e:
        logger.debug("Domain search failed for '%s': %s", company_name, e)
    return None


def scrape_emails_from_website(domain: str) -> list[dict]:
    """
    Visit company's About/Team/Contact pages and extract visible emails.
    """
    found = []
    pages_to_try = [
        f"https://{domain}/about",
        f"https://{domain}/team",
        f"https://{domain}/contact",
        f"https://{domain}/careers",
        f"https://{domain}/about-us",
        f"https://www.{domain}/contact",
        f"https://www.{domain}/about",
    ]

    email_regex = re.compile(
        r'\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b'
    )

    for page_url in pages_to_try:
        try:
            resp = requests.get(page_url, headers=HEADERS, timeout=8, allow_redirects=True)
            if resp.status_code != 200:
                continue
            # Check both raw text and decoded mailto: links
            soup = BeautifulSoup(resp.text, "html.parser")
            # mailto links
            for a in soup.select("a[href^='mailto:']"):
                email = a["href"].replace("mailto:", "").split("?")[0].strip()
                if "@" in email:
                    found.append({
                        "email": email.lower(),
                        "source": page_url,
                        "confidence": "high",
                        "name": a.get_text(strip=True),
                        "title": "",
                    })
            # Raw email patterns in page text
            for email in email_regex.findall(resp.text):
                if domain.split(".")[0] in email:
                    found.append({
                        "email": email.lower(),
                        "source": page_url,
                        "confidence": "medium",
                        "name": "",
                        "title": "",
                    })
            if found:
                break  # found something, stop
            time.sleep(1)
        except Exception:
            continue

    # Deduplicate
    seen = set()
    unique = []
    for item in found:
        if item["email"] not in seen:
            seen.add(item["email"])
            unique.append(item)
    return unique


def hunter_domain_search(domain: str) -> list[dict]:
    """
    Hunter.io free tier: domain search returns email patterns and known emails.
    50 searches/month free. Returns [] if no API key set.
    """
    if not HUNTER_API_KEY:
        return []
    url = "https://api.hunter.io/v2/domain-search"
    params = {"domain": domain, "api_key": HUNTER_API_KEY, "limit": 5}
    try:
        resp = requests.get(url, params=params, timeout=10)
        data = resp.json()
        emails = []
        # Hunter returns a pattern e.g. {first}.{last}@domain.com
        pattern = data.get("data", {}).get("pattern", "")
        for person in data.get("data", {}).get("emails", []):
            emails.append({
                "email":      person.get("value", ""),
                "name":       f"{person.get('first_name','')} {person.get('last_name','')}".strip(),
                "title":      person.get("position", ""),
                "confidence": "high" if person.get("confidence", 0) > 70 else "medium",
                "source":     "hunter.io",
            })
        return emails
    except Exception as e:
        logger.debug("Hunter.io search failed: %s", e)
    return []


def guess_emails(first: str, last: str, domain: str) -> list[dict]:
    """
    Generate email guesses from name + domain using common patterns.
    Returns list ordered by likelihood.
    """
    first = first.lower().strip().replace(" ", "")
    last  = last.lower().strip().replace(" ", "")
    if not first or not last or not domain:
        return []

    guesses = []
    for pattern in EMAIL_PATTERNS:
        try:
            email = pattern.format(
                first=first,
                last=last,
                f=first[0],
                domain=domain,
            )
            guesses.append({
                "email":      email,
                "name":       f"{first.title()} {last.title()}",
                "title":      "",
                "confidence": "guessed",
                "source":     "pattern_guess",
            })
        except (KeyError, IndexError):
            continue
    return guesses


def get_generic_fallbacks(domain: str, company: str) -> list[dict]:
    """Return generic HR/careers emails as a last resort."""
    fallbacks = []
    for prefix in GENERIC_EMAILS:
        fallbacks.append({
            "email":      f"{prefix}@{domain}",
            "name":       f"{company} {prefix.title()} Team",
            "title":      "HR / Recruiting",
            "confidence": "low",
            "source":     "generic_fallback",
        })
    return fallbacks


def find_contacts(job: dict) -> list[dict]:
    """
    Main entry point: given a job dict, return list of contacts with emails.

    Returns contacts sorted by confidence:
        high > medium > guessed > low
    """
    company = job.get("company", "")
    logger.info("Finding contacts for: %s", company)

    # Step 1: Get domain
    domain = get_company_domain(company)
    if not domain:
        logger.warning("Could not find domain for %s", company)
        # Still try generic guesses from company name
        guessed_domain = company.lower().replace(" ", "").replace(",", "") + ".com"
        domain = guessed_domain

    results = []

    # Step 2: Hunter.io (best quality)
    hunter_results = hunter_domain_search(domain)
    results.extend(hunter_results)

    # Step 3: Scrape website
    if not results:
        website_results = scrape_emails_from_website(domain)
        results.extend(website_results)

    # Step 4: Generic fallbacks (always add as backup)
    generic = get_generic_fallbacks(domain, company)
    results.extend(generic)

    # Priority sort
    confidence_order = {"high": 0, "medium": 1, "guessed": 2, "low": 3}
    results.sort(key=lambda x: confidence_order.get(x.get("confidence", "low"), 3))

    logger.info("  - Found %d contacts for %s (domain: %s)", len(results), company, domain)
    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_job = {
        "company": "Razorpay",
        "title": "Product Analyst",
        "url": "https://razorpay.com/jobs/",
    }
    contacts = find_contacts(test_job)
    for c in contacts[:5]:
        print(f"  [{c['confidence']:8s}] {c['email']:<40} {c.get('name','')}")
