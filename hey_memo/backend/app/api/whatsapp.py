from fastapi import APIRouter, Request
from app.services.nlp_service import parse_user_input, answer_query
from app.services.whatsapp_service import send_whatsapp_text, send_whatsapp_voice_note
from app.core.database import AsyncSessionLocal
from app.models.task import Task, Priority, TaskStatus
from sqlalchemy import select
from datetime import datetime

router = APIRouter(prefix="/whatsapp", tags=["whatsapp"])

# Keywords that mean "show my list"
LIST_KEYWORDS = ["list", "today", "what", "show", "tasks", "remind", "memo"]
DONE_KEYWORDS = ["done", "complete", "completed", "finished", "mark done"]
SNOOZE_KEYWORDS = ["snooze", "later", "remind later"]


@router.post("/webhook")
async def whatsapp_webhook(request: Request):
    """
    Twilio WhatsApp inbound webhook.
    Handles:
      - "list" / "today"  → show today's tasks
      - "done <task>"     → mark task done
      - "snooze"          → snooze last reminder by 1 hour
      - anything else     → treat as new task/memory to add
    """
    form = await request.form()
    incoming_msg = str(form.get("Body", "")).strip().lower()
    sender = str(form.get("From", ""))

    async with AsyncSessionLocal() as db:
        # ── Show list ────────────────────────────────────────────────────────
        if any(kw in incoming_msg for kw in LIST_KEYWORDS) and len(incoming_msg) < 20:
            result = await db.execute(
                select(Task).where(Task.status == TaskStatus.PENDING)
            )
            tasks = result.scalars().all()

            if not tasks:
                reply = "🧠 *Hey Memo* — Your list is empty! Say something to add."
            else:
                priority_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}
                lines = ["🧠 *Hey Memo — Your Tasks*\n"]
                for t in sorted(tasks, key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x.priority.value, 2)):
                    em = priority_emoji.get(t.priority.value, "⚪")
                    time_str = f" _(due {t.remind_at.strftime('%d %b %I:%M %p')})" if t.remind_at else ""
                    lines.append(f"{em} {t.title}{time_str}")
                reply = "\n".join(lines)

            send_whatsapp_text(reply, to=sender)
            return {"status": "list_sent"}

        # ── Mark done ────────────────────────────────────────────────────────
        if any(kw in incoming_msg for kw in DONE_KEYWORDS):
            # Find most recent pending task
            result = await db.execute(
                select(Task)
                .where(Task.status == TaskStatus.PENDING)
                .order_by(Task.remind_at.asc())
            )
            task = result.scalars().first()
            if task:
                task.status = TaskStatus.DONE
                await db.commit()
                reply = f"✅ Marked *{task.title}* as done! Great job 🎉"
            else:
                reply = "No pending tasks found."
            send_whatsapp_text(reply, to=sender)
            return {"status": "marked_done"}

        # ── Snooze ───────────────────────────────────────────────────────────
        if any(kw in incoming_msg for kw in SNOOZE_KEYWORDS):
            from datetime import timedelta
            result = await db.execute(
                select(Task)
                .where(Task.status == TaskStatus.PENDING, Task.reminder_sent == True)  # noqa: E712
                .order_by(Task.remind_at.desc())
            )
            task = result.scalars().first()
            if task:
                task.remind_at = datetime.utcnow() + timedelta(hours=1)
                task.reminder_sent = False
                await db.commit()
                reply = f"⏰ Snoozed *{task.title}* by 1 hour. I will remind you again!"
            else:
                reply = "Nothing to snooze right now."
            send_whatsapp_text(reply, to=sender)
            return {"status": "snoozed"}

        # ── Add new task (anything else) ─────────────────────────────────────
        parsed = await parse_user_input(incoming_msg)
        remind_at = None
        if parsed.get("remind_at"):
            try:
                remind_at = datetime.fromisoformat(parsed["remind_at"])
            except (ValueError, TypeError):
                remind_at = None

        task = Task(
            title=parsed.get("title", incoming_msg[:60]),
            description=parsed.get("description", incoming_msg),
            priority=Priority(parsed.get("priority", "medium")),
            category=parsed.get("category", "other"),
            remind_at=remind_at,
            is_memory=parsed.get("is_memory", False),
            location=parsed.get("location"),
        )
        db.add(task)
        await db.commit()

        confirmation = parsed.get("confirmation_text", f"Got it! Saved: {task.title}")
        send_whatsapp_text(f"✅ {confirmation}", to=sender)
        send_whatsapp_voice_note(confirmation)

    return {"status": "task_added"}
