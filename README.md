# AI Job Application Agent

A Python-based job hunting agent that automates job discovery, recruiter research, and personalized cold email outreach.

Job hunting involves a lot of repetitive work: searching across job portals, researching companies, finding hiring contacts, and writing individual emails. I built this project to automate as much of that process as possible.

It uses Google Gemini to generate personalized outreach emails, Gmail to send them, and SQLite to keep track of jobs and previous interactions.

The idea is simple: spend less time on repetitive job-search tasks and more time connecting with people and exploring opportunities.

## What it does

**1. Job Discovery**

Collects job openings from multiple platforms, including:
- RemoteOK
- Indeed
- LinkedIn
- Himalayas
- Wellfound

**2. Job Filtering**

Evaluates job descriptions against your skills, experience, and professional background to identify relevant opportunities.

**3. Contact Discovery**

Looks for publicly available recruiter and hiring manager contact information using:
- DuckDuckGo searches
- Company website searches
- Hunter.io (optional)
- Email pattern detection

**4. Personalized Email Generation**

Uses Google Gemini to generate cold emails based on:
- The job description
- Company information
- Your professional background
- Relevant skills and achievements

The goal is to make each email relevant to the opportunity instead of sending the same generic message everywhere.

**5. Email Delivery**

Uses Gmail SMTP to send generated emails. You can review the emails first using dry-run mode before enabling actual delivery.

**6. Application Tracking**

Uses a local SQLite database to maintain job listings, discovered contacts, and email history. This helps avoid duplicate outreach and keeps track of previous interactions.

## Project Structure

```text
job_agent/
│
├── config.py           # Profile, API keys and settings
├── orchestrator.py     # Main execution pipeline
├── job_scraper.py      # Job listing collection
├── contact_finder.py   # Recruiter and company contact discovery
├── email_generator.py  # Gemini-powered email generation
├── email_sender.py     # Gmail SMTP integration
├── tracker.py          # SQLite database and tracking
├── requirements.txt    # Python dependencies
├── colab_setup.py      # Google Colab setup
│
└── agent_data/
    ├── jobs.db
    ├── agent.log
    └── emails/
```

## Getting Started

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd job_agent
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API keys

The project uses a few external services.

**Google Gemini**

Get your API key from [Google AI Studio](https://aistudio.google.com/apikey).

Add it to `config.py`:

```python
GEMINI_API_KEY = "your_api_key"
```

**Gmail SMTP**

To send emails through Gmail:

1. Enable 2-Step Verification on your Google account.
2. Visit [Google App Passwords](https://myaccount.google.com/apppasswords).
3. Generate an App Password.
4. Add your Gmail address and App Password to `config.py`.

```python
GMAIL_ADDRESS = "your_email@gmail.com"
GMAIL_APP_PASSWORD = "your_app_password"
```

Never use your regular Gmail password.

**Hunter.io (Optional)**

Hunter.io can help discover publicly available professional email addresses.

Get an API key from [Hunter.io](https://hunter.io/) and add it to your configuration.

### 4. Configure your profile

Open `config.py` and update the `CANDIDATE` section.

Include:
- Name and contact details
- LinkedIn profile
- Professional summary
- Skills and areas of expertise
- Key achievements

The more relevant information you provide, the better the generated emails will be.

### 5. Run the agent

```bash
python orchestrator.py
```

By default, the agent runs in dry-run mode. Generated emails are saved locally instead of being sent.

Review the generated emails inside:

```text
agent_data/emails/
```

Once you're satisfied with the output, you can enable email delivery in `config.py`:

```python
DRY_RUN = False
MAX_EMAILS_PER_RUN = 5
```

Then run the agent again.

## How It Works

```text
       Job Platforms
             |
             v
        Job Scraper
             |
             v
      Relevance Scoring
             |
             v
       Contact Finder
             |
             v
     Company Research
             |
             v
     Gemini AI Generator
             |
             v
       Email Review
             |
             v
        Gmail SMTP
             |
             v
      SQLite Database
```

Each component has a separate responsibility, so individual parts can be modified or extended without changing the entire pipeline.

## Configuration

You can customize the execution through `config.py`.

| Setting | Default | Description |
|---|---|---|
| `DRY_RUN` | `True` | Generate emails without sending |
| `MAX_EMAILS_PER_RUN` | `10` | Maximum emails per execution |
| `FOLLOW_UP_DAYS` | `5` | Follow-up interval |
| `DELAY_BETWEEN_EMAILS` | `30` | Delay between emails in seconds |
| `MIN_RELEVANCE_SCORE` | `40` | Minimum job relevance score |

## Database & Tracking

The project uses SQLite, so there is no separate database server to configure.

| Table | Description |
|---|---|
| `jobs` | Collected job listings and relevance scores |
| `contacts` | Discovered recruiter and company contacts |
| `emails_sent` | Email history and sending records |

The database helps maintain a record of previously discovered opportunities and outreach activity.

## Running Automatically

You can schedule the agent to run daily using cron on macOS or Linux.

Open your crontab:

```bash
crontab -e
```

Add:

```bash
0 9 * * * cd /path/to/job_agent && python orchestrator.py >> agent_data/cron.log 2>&1
```

This schedules the agent to run every day at 9 AM.

## Potential Improvements

Some features I'd like to explore in future iterations:

- Resume analysis and job-description matching.
- More job board and company career-page integrations.
- Better email verification and contact discovery.
- Gmail API integration for tracking replies.
- A dashboard for monitoring applications and responses.
- Improved follow-up management.
- Better filtering based on experience, location, and salary expectations.

## Tech Stack

- **Language:** Python
- **AI:** Google Gemini
- **Email:** Gmail SMTP
- **Database:** SQLite
- **Job Discovery:** RemoteOK, Indeed, LinkedIn, Himalayas, Wellfound
- **Contact Discovery:** DuckDuckGo, Hunter.io
- **Web Scraping:** BeautifulSoup, Requests

## Cost

The project is designed around free-tier services.

| Service | Purpose |
|---|---|
| Google Gemini | Email generation |
| Gmail SMTP | Email delivery |
| Hunter.io | Optional contact discovery |
| SQLite | Local database |
| RemoteOK / Himalayas | Job discovery |

Usage limits and pricing depend on the respective service providers. This is not a guarantee of unlimited free usage.

## Disclaimer

This project is intended for personal job discovery and professional outreach.

- Verify job listings and contact details before reaching out.
- Respect the terms of service and scraping policies of job platforms.
- Avoid sending unsolicited emails in bulk.
- Review AI-generated emails before enabling automatic delivery.
- Never misrepresent your professional experience or qualifications.
- Keep your API keys and email credentials private.

---

Built to automate the repetitive parts of job hunting, so there's more time to focus on finding the right opportunity and making meaningful connections.
