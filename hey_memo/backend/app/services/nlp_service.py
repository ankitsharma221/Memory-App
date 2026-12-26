import json
import re
from datetime import datetime, timedelta
from typing import Optional
import google.generativeai as genai
from app.core.config import get_settings

settings = get_settings()

# Configure Gemini
genai.configure(api_key=settings.gemini_api_key)
_model = genai.GenerativeModel("gemini-1.5-flash")

PARSE_PROMPT = """
You are Memo, a smart personal assistant. Parse the user's message and extract structured data.

Today's date and time: {now}

User message: "{message}"

Return ONLY valid JSON (no markdown, no explanation) with this exact structure:
{{
  "title": "short task title (max 8 words)",
  "description": "original message or expanded description",
  "priority": "high | medium | low",
  "category": "work | personal | finance | health | family | other",
  "remind_at": "ISO 8601 datetime string OR null if no specific time",
  "is_memory": true if storing a location/item (e.g. 'passport in blue bag'), false if task/reminder,
  "location": "where something is stored OR null",
  "confirmation_text": "friendly voice confirmation, e.g. Got it! I have added your client meeting at 3pm as high priority."
}}

Priority rules:
- high: money, health, boss, urgent, deadlines, legal
- medium: work tasks, appointments, calls
- low: errands, shopping, casual things

If the user says something like "passport in blue bag" → is_memory=true, location="blue bag"
If the user says "remind me at 3pm to..." → remind_at should be today at 3pm
If user says "tomorrow" → next day same time or 9am if no time given
"""


async def parse_user_input(message: str) -> dict:
    """Send user message to Gemini and get structured task data back."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M (%A)")
    prompt = PARSE_PROMPT.format(now=now, message=message)

    try:
        response = _model.generate_content(prompt)
        raw = response.text.strip()

        # Strip markdown code fences if Gemini adds them
        raw = re.sub(r"^```json\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        data = json.loads(raw)
        return data

    except (json.JSONDecodeError, Exception) as e:
        # Fallback: store as plain medium priority task
        return {
            "title": message[:60],
            "description": message,
            "priority": "medium",
            "category": "other",
            "remind_at": None,
            "is_memory": False,
            "location": None,
            "confirmation_text": f"Got it! I have saved: {message[:60]}",
        }


async def answer_query(question: str, tasks: list[dict]) -> str:
    """Answer natural language questions about existing tasks."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M (%A)")
    task_json = json.dumps(tasks, indent=2, default=str)

    prompt = f"""
You are Memo, a friendly personal assistant. The user has asked: "{question}"

Today is {now}.

Here are all their saved tasks and memories:
{task_json}

Answer helpfully and concisely. If listing tasks, format nicely. 
Keep reply under 200 words. Be warm and conversational.
"""
    try:
        response = _model.generate_content(prompt)
        return response.text.strip()
    except Exception:
        return "Sorry, I could not process that right now. Please try again."
