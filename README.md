# 🤖 AI Job Application Agent

Zero-cost, fully automated job hunting agent that scrapes openings,
finds hiring manager emails, generates personalized cold emails via Google Gemini,
and sends them from your Gmail — hands-free.

---

## 🗂 File Structure

```
job_agent/
├── config.py           ← YOUR SETTINGS HERE (profile, API keys)
├── orchestrator.py     ← Main entry point — run this
├── job_scraper.py      ← Scrapes LinkedIn, Indeed, RemoteOK, etc.
├── contact_finder.py   ← Finds hiring manager emails
├── email_generator.py  ← Gemini AI writes personalized emails
├── email_sender.py     ← Gmail SMTP sends the emails
├── tracker.py          ← SQLite DB for deduplication & tracking
├── requirements.txt    ← Python dependencies
├── colab_setup.py      ← Google Colab instructions
└── agent_data/         ← Auto-created: DB, logs, email drafts
```

---

## ⚡ Quick Start (15 minutes)

### Step 1 — Install Python dependencies

```bash
pip install -r requirements.txt
```

### Step 2 — Get your API keys (all FREE)

#### A. Gemini API Key
1. Go to https://console.cloud.google.com/ai-platform/
2. Sign up and enable the Generative AI API
3. Create an API key and copy it
4. Paste into `config.py` → `GEMINI_API_KEY`

#### B. Gmail App Password
1. Go to https://myaccount.google.com
2. Security → **2-Step Verification** (must enable first)
3. Security → **App Passwords**
4. Select "Mail" → "Windows Computer" → Generate
5. Copy the **16-character password** → `config.py` → `GMAIL_APP_PASSWORD`

> ⚠️ NEVER use your real Gmail password. App Passwords are separate.

#### C. Hunter.io (optional — 50 free searches/month)
1. Go to https://hunter.io
2. Create free account
3. Dashboard → API → Copy key → `config.py` → `HUNTER_API_KEY`

### Step 3 — Fill in your profile

Open `config.py` and edit the `CANDIDATE` section:
- Your name, email, LinkedIn
- A 3–5 sentence summary of your background
- Your top skills
- 2–3 key achievements (one-liner each)

### Step 4 — Test (dry run)

```bash
python orchestrator.py
```

`DRY_RUN = True` by default — emails are saved to `agent_data/emails/` but NOT sent.
Review the generated emails there.

### Step 5 — Go live

In `config.py`:
```python
DRY_RUN = False
MAX_EMAILS_PER_RUN = 5   # Start with 5 to be safe
```

Then:
```bash
python orchestrator.py
```

---

## 🏗 Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   orchestrator.py                        │
│                  (Pipeline Control)                      │
└──┬──────────┬──────────────┬──────────────┬─────────────┘
   │          │              │              │
   ▼          ▼              ▼              ▼
job_scraper  contact_finder  email_generator  email_sender
   │          │              │              │
   ▼          ▼              ▼              ▼
RemoteOK    DuckDuckGo      Gemini API    Gmail SMTP
Indeed      Website scrape  (gemini-1.5-pro) (App Password)
LinkedIn    Hunter.io       Gemini model
Himalayas   Pattern guess
Wellfound
   │
   ▼
tracker.py (SQLite)
  - Deduplication
  - Email history
  - Follow-up scheduling
```

---

## 📊 What Gets Tracked

The SQLite database (`agent_data/jobs.db`) tracks:

| Table | What it stores |
|-------|---------------|
| `jobs` | All scraped job listings with scores |
| `contacts` | Emails found per company |
| `emails_sent` | Full log of every email sent |

This means:
- ✅ Never email the same company twice (unless you want to)
- ✅ Know which jobs have been emailed vs. new
- ✅ Auto-schedule follow-ups after N days

---

## 🔧 Configuration Reference

| Setting | Default | Description |
|---------|---------|-------------|
| `DRY_RUN` | `True` | Save emails without sending |
| `MAX_EMAILS_PER_RUN` | `10` | Safety cap |
| `FOLLOW_UP_DAYS` | `5` | Days before follow-up |
| `DELAY_BETWEEN_EMAILS` | `30` | Seconds between sends |
| `MIN_RELEVANCE_SCORE` | `40` | Skip jobs below this score |

---

## 🐛 Troubleshooting

**"Gmail auth failed"**
→ You used your real password. Generate an App Password instead.
→ Make sure 2-Step Verification is ON first.

**"Gemini API error"**
→ Check your API key in config.py
→ Make sure your `GEMINI_API_KEY` is set and the Generative AI API is enabled in Google Cloud.

**"No jobs found"**
→ Indeed/LinkedIn may be rate-limiting. Wait 30 minutes and retry.
→ Check agent_data/agent.log for details.

**"Domain not found for company X"**
→ DuckDuckGo search returned no useful results.
→ The agent will fall back to generic emails (hr@company.com etc.)

---

## 📈 Scaling Up

| Feature | How to enable |
|---------|--------------|
| More job sources | Add a scraper function to `job_scraper.py` |
| Better email finding | Add ZeroMX verification (free) |
| Resume attachment | Set `attachment_path` in `email_sender.py` |
| Daily auto-run | Use `cron` (Mac/Linux) or Task Scheduler (Windows) |
| Track replies | Connect Gmail API to monitor inbox |

### Cron setup (run daily at 9am):
```bash
# Edit crontab
crontab -e

# Add this line:
0 9 * * * cd /path/to/job_agent && python orchestrator.py >> agent_data/cron.log 2>&1
```

---

## ⚖️ Legal & Ethics

- Only apply to publicly posted jobs
- Never misrepresent your background
- Respect robots.txt and rate limits
- Keep email volume low (5–10/day)
- Review AI-generated emails before going live

---

## 🆓 Cost Breakdown

| Service | Free Tier |
|---------|-----------|
| Gemini API | Google Cloud free tier credits may apply |
| Gmail SMTP | Free (unlimited with App Password) |
| Hunter.io | 50 searches/month |
| RemoteOK API | Unlimited |
| Himalayas API | Unlimited |
| Indeed scraping | Free (rate-limited) |
| LinkedIn scraping | Free (rate-limited) |

**Total cost to run: $0/month** (within free tiers)
