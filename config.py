"""
config.py — Central configuration for the AI Job Application Agent
Edit this file before running the agent.
"""

# ─────────────────────────────────────────────
# YOUR PROFILE  (fill this in!)
# ─────────────────────────────────────────────
CANDIDATE = {
    "name": "Meet Chaudhari",
    "email": "mruganchaudhari@gmail.com",
    "phone": "+91-9313252098",
    "linkedin": "https://www.linkedin.com/in/meet-chaudhari2612/",
    "location": "Ahmedabad, India (Open to Remote)",
    # Paste a short summary of your background (3-5 sentences)
"summary": (
    "I'm a Machine Learning Engineer with experience in building and deploying "
    "data-driven solutions. I have worked with Python, SQL, and machine learning "
    "algorithms to develop predictive models and real-time systems. I'm passionate "
    "about designing scalable ML pipelines and delivering impactful solutions "
    "that solve real-world problems."
),

# Key skills (used in email personalization)
"skills": [
    "Machine Learning", "Python", "SQL", "Scikit-learn",
    "XGBoost", "TensorFlow", "Time Series Forecasting",
    "Data Preprocessing", "Model Deployment", "Flask",
    "AWS EC2", "Pandas", "NumPy", "MLOps Basics"
],

# Notable achievements — one-liners
"achievements": [
    "Developed and deployed forecasting models using XGBoost and Prophet for real-time decision-making",
    "Built and deployed ML models on AWS EC2 using Flask for scalable predictions",
    "Improved prediction accuracy and business insights through feature engineering and model optimization",
]
}

# ─────────────────────────────────────────────
# JOB SEARCH SETTINGS
# ─────────────────────────────────────────────
JOB_TITLES = [
    "ML Engineer",
    "Machine Learning Engineer",
    "Data Scientist",
    "AI/ML Engineer",
]

# Add cities you're open to. Use "Remote" for remote jobs.
TARGET_LOCATIONS = ["Remote", "Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Pune"]

# How many jobs to fetch per source per title
JOBS_PER_QUERY = 20

# Score threshold (0–100). Jobs below this are skipped.
MIN_RELEVANCE_SCORE = 40

# ─────────────────────────────────────────────
# API KEYS  (free tiers — see README for how to get them)
# ─────────────────────────────────────────────
GEMINI_API_KEY = "AIzaSyCFau4hWU4k1XiRPhpduakk_MaEAds9goM"  # Set your Google Gemini API key here

# Gmail — use an App Password (NOT your real password)
# Guide: myaccount.google.com -> Security -> 2-Step Verification -> App Passwords
GMAIL_ADDRESS  = "mruganchaudhari@gmail.com"
GMAIL_APP_PASSWORD = "oyzx dwmv ngid xxgn"   # 16-char App Password

# Hunter.io free tier (50 searches/month) — optional but improves email finding
HUNTER_API_KEY = ""   # hunter.io -> free signup

# ─────────────────────────────────────────────
# BEHAVIOR SETTINGS
# ─────────────────────────────────────────────
DRY_RUN = False          # True = generate emails but DON'T send. Set False to send.
MAX_EMAILS_PER_RUN = 10  # Safety cap per run
FOLLOW_UP_DAYS = 5       # Days to wait before sending follow-up
DELAY_BETWEEN_EMAILS = 30  # Seconds between sends (avoid spam filters)

# ─────────────────────────────────────────────
# FILE PATHS
# ─────────────────────────────────────────────
DB_PATH       = "agent_data/jobs.db"
LOG_PATH      = "agent_data/agent.log"
OUTPUT_CSV    = "agent_data/jobs_found.csv"
EMAILS_DIR    = "agent_data/emails"
