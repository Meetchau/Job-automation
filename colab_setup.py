# ============================================================
# AI Job Application Agent — Google Colab Setup
# Copy-paste each cell into a new Colab notebook
# ============================================================

# ─── CELL 1: Install dependencies ───────────────────────────
"""
!pip install requests beautifulsoup4 lxml playwright -q
!playwright install chromium
!mkdir -p agent_data/emails
"""

# ─── CELL 2: Upload your files ──────────────────────────────
"""
# Upload all .py files using the Files panel on the left,
# or run this to clone from your repo:
# !git clone https://github.com/YOUR_USERNAME/job-agent.git
# %cd job-agent
"""

# ─── CELL 3: Configure secrets ──────────────────────────────
"""
# Use Colab Secrets (key icon in left panel) to store:
#   GEMINI_API_KEY
#   GMAIL_ADDRESS
#   GMAIL_APP_PASSWORD
#   HUNTER_API_KEY  (optional)

from google.colab import userdata
import config

config.GEMINI_API_KEY     = userdata.get("GEMINI_API_KEY")
config.GMAIL_ADDRESS      = userdata.get("GMAIL_ADDRESS")
config.GMAIL_APP_PASSWORD = userdata.get("GMAIL_APP_PASSWORD")
config.HUNTER_API_KEY     = userdata.get("HUNTER_API_KEY") or ""
"""

# ─── CELL 4: Fill in your profile ───────────────────────────
"""
import config

config.CANDIDATE = {
    "name":     "Your Full Name",
    "email":    "your@email.com",
    "phone":    "+91-XXXXXXXXXX",
    "linkedin": "https://linkedin.com/in/yourprofile",
    "location": "Bengaluru, India (Open to Remote)",
    "summary":  (
        "2+ years in product analytics and growth. "
        "Built data pipelines and dashboards used by 5+ teams. "
        "Passionate about turning data into product decisions."
    ),
    "skills":       ["Product Analytics", "SQL", "Python", "A/B Testing", "Figma", "Jira"],
    "achievements": [
        "Improved retention by 18% through cohort analysis",
        "Built dashboard adopted by 3 internal teams",
    ],
}
"""

# ─── CELL 5: Run the agent ───────────────────────────────────
"""
# First time: run in DRY RUN mode to review generated emails
config.DRY_RUN = True

from orchestrator import main
main()

# Check generated emails:
import os
for f in os.listdir("agent_data/emails"):
    print(f"\n{'='*50}\n{f}\n{'='*50}")
    with open(f"agent_data/emails/{f}") as fp:
        print(fp.read())
"""

# ─── CELL 6: Go LIVE ─────────────────────────────────────────
"""
# After reviewing, set DRY_RUN = False to send real emails
config.DRY_RUN = False
config.MAX_EMAILS_PER_RUN = 5  # start small

from orchestrator import main
main()
"""

# ─── CELL 7: Schedule daily runs (Colab) ─────────────────────
"""
import time
import schedule

def daily_run():
    from orchestrator import main
    main()

schedule.every().day.at("09:00").do(daily_run)

while True:
    schedule.run_pending()
    time.sleep(60)
"""
