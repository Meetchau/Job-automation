"""
email_generator.py — Uses Google Gemini to generate highly personalized cold emails.

Generates two types:
  1. Initial outreach email (cold email)
  2. Follow-up email (after no response)

Prompts are carefully engineered for:
  - Conciseness (hiring managers are busy)
  - Specificity (mentions company/product insights)
  - Clear ask (not begging, just professional)
  - Strong hook in subject line
"""

import json
import logging
import re
import google.genai as genai
from google.genai import types
from config import GEMINI_API_KEY, CANDIDATE

logger = logging.getLogger(__name__)

GEMINI_MODEL = "gemini-2.0-flash"
MAX_TEMPERATURE = 0.2


def call_gemini(system_prompt: str, user_prompt: str, max_tokens: int = 800) -> str:
    """Call Gemini API and return the text response."""
    if not GEMINI_API_KEY:
        logger.error("Gemini API key is not configured.")
        return ""

    client = genai.Client(api_key=GEMINI_API_KEY)

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=[{"role": "user", "parts": [{"text": user_prompt}]}],
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=MAX_TEMPERATURE,
                max_output_tokens=max_tokens,
            ),
        )

        if response.candidates and response.candidates[0].content.parts:
            return response.candidates[0].content.parts[0].text.strip()
        else:
            logger.error("No content in Gemini response")
            return ""
    except Exception as e:
        logger.error("Gemini API error: %s", e)
        return ""


def generate_initial_email(job: dict, contact: dict) -> dict:
    """
    Generate a personalized cold email for a job application.

    Returns dict with keys: subject, body
    """
    candidate = CANDIDATE
    contact_name  = contact.get("name", "Hiring Manager")
    contact_title = contact.get("title", "")

    # First name only for greeting
    first_name = contact_name.split()[0] if contact_name and contact_name != "Hiring Manager" else "there"

    system_prompt = """You are an expert career coach helping a candidate write cold outreach emails 
for product roles. Your emails are:
- Concise (150–200 words max for body)
- Specific to the company — mention 1 real product insight or recent news
- Confident but not arrogant
- Professional yet warm
- Action-oriented with one clear ask

NEVER write generic phrases like:
- "I am writing to express my interest..."
- "I believe I would be a great fit..."
- "Please find attached my resume..."

Output ONLY valid JSON with keys: "subject" and "body". No extra text."""

    user_prompt = f"""
Generate a cold email for this situation:

CANDIDATE:
Name: {candidate['name']}
Background: {candidate['summary']}
Top Skills: {', '.join(candidate['skills'][:6])}
Key Achievement: {candidate['achievements'][0]}
LinkedIn: {candidate['linkedin']}

TARGET JOB:
Title: {job['title']}
Company: {job['company']}
Location: {job['location']}
Job Description (snippet): {job.get('description', 'Not available')[:600]}

RECIPIENT:
Name: {contact_name}
Title: {contact_title or 'Hiring Manager / Team Lead'}

INSTRUCTIONS:
1. Subject line: Use a specific hook — mention the company name or role.
   Examples: "Product Analyst @ {job['company']} — Quick intro from [Name]"
             "[Name] -> {job['title']} role | {job['company']}"
2. Opening: Start with something specific about {job['company']} (their product, 
   recent launch, or industry angle) — NOT about the candidate.
3. Middle: Bridge to candidate's most relevant experience in 2–3 lines.
4. CTA: Ask for a 15-minute call. Include LinkedIn URL.
5. Signature: Just name, LinkedIn, phone.

Return JSON only:
{{"subject": "...", "body": "..."}}
"""

    logger.info("Generating email for %s @ %s...", job["title"], job["company"])
    response_text = call_gemini(system_prompt, user_prompt, max_tokens=600)

    # Parse JSON safely
    try:
        # Gemini sometimes wraps in ```json — strip it
        clean = re.sub(r"```json|```", "", response_text).strip()
        result = json.loads(clean)
        return {"subject": result["subject"], "body": result["body"]}
    except (json.JSONDecodeError, KeyError) as e:
        logger.warning("JSON parse failed, using raw response. Error: %s", e)
        # Fallback: use raw text as body
        return {
            "subject": f"{job['title']} Opportunity – {candidate['name']}",
            "body":    response_text,
        }


def generate_followup_email(job: dict, original: dict, days_elapsed: int) -> dict:
    """
    Generate a brief follow-up email for no-response situations.

    original: dict with 'subject' and 'body' of the first email.
    """
    candidate = CANDIDATE

    system_prompt = """You write short, non-desperate follow-up emails.
Rules:
- Max 80 words in body
- Reference the original email naturally  
- Add one NEW value point (article, insight, idea)
- No guilt-tripping or apologies
Output only JSON: {"subject": "...", "body": "..."}"""

    user_prompt = f"""
Write a follow-up to this cold email that got no reply after {days_elapsed} days.

Original subject: {original['subject']}
Company: {job['company']}
Role applied for: {job['title']}
Candidate: {candidate['name']}
LinkedIn: {candidate['linkedin']}

Keep it SHORT and add one fresh insight about {job['company']}'s product space.
Return JSON only: {{"subject": "...", "body": "..."}}
"""

    response_text = call_gemini(system_prompt, user_prompt, max_tokens=300)

    try:
        clean = re.sub(r"```json|```", "", response_text).strip()
        result = json.loads(clean)
        return {"subject": result["subject"], "body": result["body"]}
    except Exception:
        return {
            "subject": f"Re: {original['subject']}",
            "body":    f"Hi,\n\nJust following up on my note from {days_elapsed} days ago about the {job['title']} role at {job['company']}.\n\nWould love to connect if timing works — {candidate['linkedin']}\n\nBest,\n{candidate['name']}",
        }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Test with a sample job
    sample_job = {
        "title":       "Product Analyst",
        "company":     "Razorpay",
        "location":    "Bengaluru",
        "description": "We are looking for a Product Analyst to work closely with our payments team.",
        "job_id":      "test123",
    }
    sample_contact = {
        "name":  "Priya Sharma",
        "title": "Product Manager",
        "email": "priya@razorpay.com",
    }

    email = generate_initial_email(sample_job, sample_contact)
    print("\n" + "="*60)
    print(f"SUBJECT: {email['subject']}")
    print("="*60)
    print(email["body"])
    print("="*60)
