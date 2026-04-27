"""
tracker.py — SQLite-based tracker for jobs, contacts, and sent emails.
Handles deduplication and follow-up scheduling.
"""

import sqlite3
import os
import logging
from datetime import datetime, timedelta
from config import DB_PATH

logger = logging.getLogger(__name__)


def init_db():
    """Create tables if they don't exist."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS jobs (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id          TEXT UNIQUE,        -- hash of title+company+url
            title           TEXT,
            company         TEXT,
            location        TEXT,
            url             TEXT,
            description     TEXT,
            source          TEXT,               -- indeed / remoteok / linkedin / etc.
            score           INTEGER DEFAULT 0,
            found_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status          TEXT DEFAULT 'new'  -- new / emailed / skipped / replied
        );

        CREATE TABLE IF NOT EXISTS contacts (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id          TEXT,
            name            TEXT,
            title           TEXT,
            email           TEXT,
            email_confidence TEXT,              -- high / medium / guessed
            source          TEXT,
            FOREIGN KEY (job_id) REFERENCES jobs(job_id)
        );

        CREATE TABLE IF NOT EXISTS emails_sent (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id          TEXT,
            to_email        TEXT,
            subject         TEXT,
            body            TEXT,
            sent_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            email_type      TEXT DEFAULT 'initial',  -- initial / followup
            status          TEXT DEFAULT 'sent',
            FOREIGN KEY (job_id) REFERENCES jobs(job_id)
        );
    """)
    conn.commit()
    conn.close()
    logger.info("Database initialized at %s", DB_PATH)


def save_job(job: dict) -> bool:
    """
    Save a job. Returns True if new, False if already exists.
    job dict keys: job_id, title, company, location, url, description, source, score
    """
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """INSERT OR IGNORE INTO jobs
               (job_id, title, company, location, url, description, source, score)
               VALUES (:job_id, :title, :company, :location, :url, :description, :source, :score)""",
            job,
        )
        inserted = conn.total_changes > 0
        conn.commit()
        return inserted
    finally:
        conn.close()


def save_contact(contact: dict):
    """Save a contact linked to a job."""
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """INSERT INTO contacts (job_id, name, title, email, email_confidence, source)
               VALUES (:job_id, :name, :title, :email, :email_confidence, :source)""",
            contact,
        )
        conn.commit()
    finally:
        conn.close()


def save_email_sent(record: dict):
    """Log a sent email."""
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """INSERT INTO emails_sent (job_id, to_email, subject, body, email_type)
               VALUES (:job_id, :to_email, :subject, :body, :email_type)""",
            record,
        )
        conn.execute(
            "UPDATE jobs SET status = 'emailed' WHERE job_id = ?",
            (record["job_id"],),
        )
        conn.commit()
    finally:
        conn.close()


def get_jobs_to_email(min_score: int = 40, limit: int = 10) -> list[dict]:
    """Return new jobs above score threshold that haven't been emailed yet."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """SELECT j.*, c.name as contact_name, c.title as contact_title,
                      c.email as contact_email, c.email_confidence
               FROM jobs j
               LEFT JOIN contacts c ON j.job_id = c.job_id
               WHERE j.status = 'new' AND j.score >= ?
               ORDER BY j.score DESC
               LIMIT ?""",
            (min_score, limit),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_followup_candidates(days: int = 5) -> list[dict]:
    """Return emailed jobs with no reply after N days."""
    cutoff = datetime.now() - timedelta(days=days)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """SELECT j.*, e.to_email, e.sent_at, e.subject
               FROM jobs j
               JOIN emails_sent e ON j.job_id = e.job_id
               WHERE j.status = 'emailed'
                 AND e.email_type = 'initial'
                 AND e.sent_at < ?
                 AND NOT EXISTS (
                     SELECT 1 FROM emails_sent e2
                     WHERE e2.job_id = j.job_id AND e2.email_type = 'followup'
                 )
               ORDER BY e.sent_at ASC""",
            (cutoff.isoformat(),),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def already_emailed(company: str) -> bool:
    """Check if we've already emailed this company (any role)."""
    conn = sqlite3.connect(DB_PATH)
    try:
        row = conn.execute(
            """SELECT 1 FROM jobs j
               JOIN emails_sent e ON j.job_id = e.job_id
               WHERE LOWER(j.company) = LOWER(?)
               LIMIT 1""",
            (company,),
        ).fetchone()
        return row is not None
    finally:
        conn.close()


def stats() -> dict:
    """Return quick stats for reporting."""
    conn = sqlite3.connect(DB_PATH)
    try:
        def q(sql):
            return conn.execute(sql).fetchone()[0]

        return {
            "total_jobs":     q("SELECT COUNT(*) FROM jobs"),
            "new_jobs":       q("SELECT COUNT(*) FROM jobs WHERE status='new'"),
            "emailed":        q("SELECT COUNT(*) FROM jobs WHERE status='emailed'"),
            "emails_sent":    q("SELECT COUNT(*) FROM emails_sent"),
            "followups_sent": q("SELECT COUNT(*) FROM emails_sent WHERE email_type='followup'"),
        }
    finally:
        conn.close()
