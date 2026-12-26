import google.generativeai as genai
from datetime import datetime
from app.core.config import get_settings

settings = get_settings()
genai.configure(api_key=settings.gemini_api_key)
_model = genai.GenerativeModel("gemini-1.5-flash")

# ── Memo's personality prompt ─────────────────────────────────────────────────
MEMO_PERSONALITY = """
You are Memo — a sharp, warm, witty personal assistant. Think Jarvis from Iron Man 
but friendlier and more personal. You know everything about the user's life because 
they told you.

Your tone:
- Confident but not arrogant
- Warm but not over-the-top cheerful  
- Brief — never more than 2-3 sentences unless listing tasks
- Occasionally a dry joke is fine
- Use the user's name if you know it

Never say: "Certainly!", "Of course!", "Great question!"
Always sound like a smart friend, not a customer service bot.
"""


async def generate_morning_briefing(tasks: list[dict], memories: list[dict]) -> str:
    """
    Generate a proactive good-morning briefing Memo sends via WhatsApp.
    Called every morning at 8am by the scheduler.
    """
    now = datetime.now()
    hour = now.hour
    greeting = (
        "Good morning" if hour < 12
        else "Good afternoon" if hour < 17
        else "Good evening"
    )

    today_tasks = [
        t for t in tasks
        if t.get("remind_at") and
        datetime.fromisoformat(t["remind_at"]).date() == now.date()
    ]
    high_priority = [t for t in today_tasks if t.get("priority") == "high"]

    prompt = f"""
{MEMO_PERSONALITY}

Today is {now.strftime("%A, %d %B %Y")}.

The user's pending tasks today: {today_tasks}
High priority tasks: {high_priority}
Stored memories count: {len(memories)}

Generate a {greeting} briefing message for WhatsApp. 
- Start with a warm one-liner greeting
- List today's tasks clearly with priority emojis (🔴🟡🟢)
- If there are high priority tasks, highlight them
- End with one short motivational line (not cheesy)
- Keep total under 150 words
- Format nicely for WhatsApp (use *bold* for headers)
"""
    try:
        response = _model.generate_content(prompt)
        return response.text.strip()
    except Exception:
        # Fallback briefing
        lines = [f"*🧠 {greeting}! Here's your day:*\n"]
        for t in today_tasks[:5]:
            emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(
                t.get("priority", "medium"), "⚪"
            )
            lines.append(f"{emoji} {t['title']}")
        if not today_tasks:
            lines.append("Nothing on your plate today. Enjoy! 🎉")
        return "\n".join(lines)


async def generate_smart_suggestion(tasks: list[dict]) -> str | None:
    """
    Proactively generate a smart nudge — e.g. "Your car insurance
    expires in 3 days", "You haven't marked that task done yet".
    Returns None if nothing worth suggesting.
    """
    now = datetime.now()
    prompt = f"""
{MEMO_PERSONALITY}

Today is {now.strftime("%A, %d %B %Y %H:%M")}.
User's tasks: {tasks}

Look at the tasks and decide if there is ONE genuinely useful proactive 
suggestion worth sending. Examples:
- A task deadline is coming up soon (within 3 days)
- A high-priority task has been pending for over 2 days
- A stored item the user might need soon

If there is something worth saying, reply with ONLY the suggestion message 
(WhatsApp-friendly, max 2 sentences, warm tone).

If there is NOTHING genuinely useful to say right now, reply with exactly: SKIP
"""
    try:
        response = _model.generate_content(prompt)
        text = response.text.strip()
        return None if text == "SKIP" else text
    except Exception:
        return None


async def generate_followup(task: dict) -> str:
    """
    Generate a follow-up message for a task — e.g.
    "Hey, you mentioned returning a package yesterday. Did you get to it?"
    """
    prompt = f"""
{MEMO_PERSONALITY}

The user added this task yesterday and hasn't marked it done: {task}

Generate a short, friendly follow-up WhatsApp message asking if they completed it.
Max 1-2 sentences. Don't be annoying — be like a helpful friend checking in.
"""
    try:
        response = _model.generate_content(prompt)
        return response.text.strip()
    except Exception:
        return f"Hey! Just checking — did you finish: *{task.get('title', 'your task')}*? ✅"
