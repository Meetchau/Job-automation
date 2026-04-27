"""
orchestrator.py — Master pipeline for the AI Job Application Agent.

Run this file to execute the full agent:
    python orchestrator.py

Pipeline:
  1. Scrape jobs from all sources
  2. Score and filter relevant jobs
  3. Find contact emails for each company
  4. Generate personalized cold emails (via Gemini)
  5. Send emails (or save to disk in dry-run mode)
  6. Schedule follow-ups
  7. Print summary report
"""

import os
import csv
import logging
import sys
from datetime import datetime
from config import (
    DB_PATH, LOG_PATH, OUTPUT_CSV, MIN_RELEVANCE_SCORE,
    MAX_EMAILS_PER_RUN, FOLLOW_UP_DAYS, DRY_RUN, CANDIDATE
)
from tracker import init_db, save_job, save_contact, save_email_sent, \
                    get_jobs_to_email, get_followup_candidates, already_emailed, stats
from job_scraper import scrape_all_jobs
from contact_finder import find_contacts
from email_generator import generate_initial_email, generate_followup_email
from email_sender import send_email, test_connection

# ──────────────────────────────────────────────
# Logging setup
# ──────────────────────────────────────────────
os.makedirs("agent_data", exist_ok=True)
os.makedirs("agent_data/emails", exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    handlers=[
        logging.FileHandler(LOG_PATH),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger("orchestrator")


def banner(text: str, char: str = "─", width: int = 60):
    print(f"\n{'─'*width}")
    print(f"  {text}")
    print(f"{'─'*width}")


# ──────────────────────────────────────────────
# STEP 1: Scrape jobs
# ──────────────────────────────────────────────
def step_scrape_and_store():
    banner("STEP 1 — Scraping jobs from all sources...")
    jobs = scrape_all_jobs()

    new_count = 0
    for job in jobs:
        if job["score"] < MIN_RELEVANCE_SCORE:
            continue
        is_new = save_job(job)
        if is_new:
            new_count += 1

    logger.info("Scraped %d jobs, %d new (score >= %d)", len(jobs), new_count, MIN_RELEVANCE_SCORE)

    # Export to CSV for manual review
    if jobs:
        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["score","title","company","location","source","url"])
            writer.writeheader()
            for j in sorted(jobs, key=lambda x: x["score"], reverse=True):
                writer.writerow({k: j.get(k,"") for k in writer.fieldnames})
        logger.info("Jobs exported to %s", OUTPUT_CSV)

    return new_count


# ──────────────────────────────────────────────
# STEP 2: Find contacts & generate emails
# ──────────────────────────────────────────────
def step_find_contacts_and_email():
    banner("STEP 2 — Finding contacts & generating emails...")

    jobs = get_jobs_to_email(min_score=MIN_RELEVANCE_SCORE, limit=MAX_EMAILS_PER_RUN)
    logger.info("Jobs queued for emailing: %d", len(jobs))

    emails_sent = 0
    for job in jobs:
        company = job["company"]

        # Skip if we've already contacted this company
        if already_emailed(company):
            logger.info("Skipping %s — already contacted", company)
            continue

        logger.info("\nProcessing: %s @ %s", job["title"], company)

        # Find contacts
        contacts = find_contacts(job)
        if not contacts:
            logger.warning("  No contacts found for %s", company)
            continue

        # Save best contact
        best_contact = contacts[0]
        save_contact({
            "job_id":           job["job_id"],
            "name":             best_contact.get("name", ""),
            "title":            best_contact.get("title", ""),
            "email":            best_contact.get("email", ""),
            "email_confidence": best_contact.get("confidence", "low"),
            "source":           best_contact.get("source", ""),
        })

        # Generate personalized email
        email_content = generate_initial_email(job, best_contact)
        if not email_content.get("subject") or not email_content.get("body"):
            logger.warning("  Email generation failed for %s", company)
            continue

        # Send (or save in dry-run)
        success = send_email(
            to_email=best_contact["email"],
            subject=email_content["subject"],
            body=email_content["body"],
            job_id=job["job_id"],
            from_name=CANDIDATE["name"],
        )

        if success:
            save_email_sent({
                "job_id":     job["job_id"],
                "to_email":   best_contact["email"],
                "subject":    email_content["subject"],
                "body":       email_content["body"],
                "email_type": "initial",
            })
            emails_sent += 1
            logger.info("%s → %s", company, best_contact["email"])
        else:
            logger.warning("  Failed to send for %s", company)

    logger.info("Emails processed: %d / %d", emails_sent, len(jobs))
    return emails_sent


# ──────────────────────────────────────────────
# STEP 3: Follow-ups
# ──────────────────────────────────────────────
def step_send_followups():
    banner(f"STEP 3 — Sending follow-ups (no reply after {FOLLOW_UP_DAYS} days)...")

    candidates = get_followup_candidates(days=FOLLOW_UP_DAYS)
    logger.info("Follow-up candidates: %d", len(candidates))

    sent = 0
    for job in candidates:
        original = {
            "subject": job.get("subject", ""),
            "body":    "",
        }
        days_elapsed = FOLLOW_UP_DAYS  # approximate

        followup = generate_followup_email(job, original, days_elapsed)
        success = send_email(
            to_email=job["to_email"],
            subject=followup["subject"],
            body=followup["body"],
            job_id=job["job_id"],
            from_name=CANDIDATE["name"],
        )
        if success:
            save_email_sent({
                "job_id":     job["job_id"],
                "to_email":   job["to_email"],
                "subject":    followup["subject"],
                "body":       followup["body"],
                "email_type": "followup",
            })
            sent += 1
            logger.info("  ↩️  Follow-up sent → %s", job["company"])

    return sent


# ──────────────────────────────────────────────
# SUMMARY REPORT
# ──────────────────────────────────────────────
def print_summary(new_jobs: int, emails_sent: int, followups_sent: int):
    db_stats = stats()
    banner("AGENT RUN SUMMARY", char="=")
    print(f"""
  Mode         : {'DRY RUN (no real emails sent)' if DRY_RUN else 'LIVE (real emails sent)'}
  ─────────────────────────────────────
  New jobs found    : {new_jobs}
  Emails generated  : {emails_sent}
  Follow-ups sent   : {followups_sent}
  ─────────────────────────────────────
  Total jobs in DB  : {db_stats['total_jobs']}
  Total emails sent : {db_stats['emails_sent']}
  Total follow-ups  : {db_stats['followups_sent']}
  ─────────────────────────────────────
  Jobs CSV       : {OUTPUT_CSV}
  Email drafts   : agent_data/emails/
  Log file       : {LOG_PATH}
  Database       : {DB_PATH}
""")
    if DRY_RUN:
        print("  ⚡ To send real emails: set DRY_RUN = False in config.py")
    print("─" * 60)


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────
def main():
    banner("AI JOB APPLICATION AGENT — Starting...", char="=")
    logger.info("Agent started at %s", datetime.now().isoformat())
    logger.info("Mode: %s", "DRY RUN" if DRY_RUN else "LIVE")

    # Initialize database
    init_db()

    # Verify Gmail (only in live mode)
    if not DRY_RUN:
        if not test_connection():
            logger.error("Gmail connection failed. Exiting.")
            sys.exit(1)

    # Run pipeline
    new_jobs      = step_scrape_and_store()
    emails_sent   = step_find_contacts_and_email()
    followups_sent = step_send_followups()

    # Report
    print_summary(new_jobs, emails_sent, followups_sent)
    logger.info("Agent completed at %s", datetime.now().isoformat())


if __name__ == "__main__":
    main()
