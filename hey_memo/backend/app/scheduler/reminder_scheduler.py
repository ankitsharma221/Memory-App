from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy import select
from datetime import datetime, timedelta

from app.core.database import AsyncSessionLocal
from app.models.task import Task, TaskStatus
from app.services.whatsapp_service import (
    send_whatsapp_text,
    send_whatsapp_voice_note,
    build_reminder_text,
    build_reminder_voice,
)
from app.services.memo_brain import (
    generate_morning_briefing,
    generate_smart_suggestion,
    generate_followup,
)

scheduler = AsyncIOScheduler()


# ── Reminder checker (every minute) ─────────────────────────────────────────

async def check_and_fire_reminders():
    """
    Runs every minute. Finds tasks whose remind_at is due and fires
    WhatsApp text + voice note reminders.
    """
    now = datetime.utcnow()
    window_end = now + timedelta(minutes=1)

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Task).where(
                Task.status == TaskStatus.PENDING,
                Task.remind_at != None,       # noqa: E711
                Task.remind_at <= window_end,
                Task.reminder_sent == False,  # noqa: E712
            )
        )
        due_tasks = result.scalars().all()

        for task in due_tasks:
            task_dict = task.to_dict()

            # WhatsApp text reminder
            send_whatsapp_text(build_reminder_text(task_dict))

            # WhatsApp voice note
            send_whatsapp_voice_note(build_reminder_voice(task_dict))

            task.reminder_sent = True
            await db.commit()
            print(f"[Scheduler] 🔔 Fired reminder: {task.title}")


# ── Morning briefing (every day at 8am) ─────────────────────────────────────

async def send_morning_briefing():
    """
    Proactive good-morning message with today's priority list.
    Memo reaches out to YOU — you don't have to ask.
    """
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Task).where(Task.status == TaskStatus.PENDING)
        )
        all_tasks = result.scalars().all()
        tasks_data = [t.to_dict() for t in all_tasks]
        memories = [t for t in tasks_data if t.get("is_memory")]
        tasks = [t for t in tasks_data if not t.get("is_memory")]

    briefing = await generate_morning_briefing(tasks, memories)
    send_whatsapp_text(f"{briefing}")
    send_whatsapp_voice_note(briefing)
    print("[Scheduler] 🌅 Morning briefing sent.")


# ── Smart nudge (every day at 6pm) ───────────────────────────────────────────

async def send_smart_nudge():
    """
    Memo proactively checks if anything needs your attention —
    upcoming deadlines, overdue tasks — and sends one smart message.
    """
    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Task).where(Task.status == TaskStatus.PENDING)
        )
        tasks_data = [t.to_dict() for t in result.scalars().all()]

    suggestion = await generate_smart_suggestion(tasks_data)
    if suggestion:
        send_whatsapp_text(f"💡 {suggestion}")
        print("[Scheduler] 💡 Smart nudge sent.")


# ── Follow-up checker (every day at noon) ────────────────────────────────────

async def send_followups():
    """
    For tasks added yesterday that are still pending,
    Memo sends a friendly follow-up: "Did you get to this?"
    """
    yesterday_start = datetime.utcnow() - timedelta(days=2)
    yesterday_end = datetime.utcnow() - timedelta(days=1)

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(Task).where(
                Task.status == TaskStatus.PENDING,
                Task.is_memory == False,           # noqa: E712
                Task.remind_at == None,            # noqa: E711 — no-time tasks only
                Task.created_at >= yesterday_start,
                Task.created_at <= yesterday_end,
            )
        )
        overdue_tasks = result.scalars().all()

    for task in overdue_tasks[:2]:   # max 2 follow-ups per day
        msg = await generate_followup(task.to_dict())
        send_whatsapp_text(msg)
        print(f"[Scheduler] 🔄 Follow-up sent for: {task.title}")


# ── Start / stop ─────────────────────────────────────────────────────────────

def start_scheduler():
    # Every minute — reminder checker
    scheduler.add_job(
        check_and_fire_reminders,
        trigger=IntervalTrigger(minutes=1),
        id="reminder_checker",
        replace_existing=True,
    )
    # Every day at 8:00am — morning briefing
    scheduler.add_job(
        send_morning_briefing,
        trigger=CronTrigger(hour=8, minute=0),
        id="morning_briefing",
        replace_existing=True,
    )
    # Every day at 6:00pm — smart nudge
    scheduler.add_job(
        send_smart_nudge,
        trigger=CronTrigger(hour=18, minute=0),
        id="smart_nudge",
        replace_existing=True,
    )
    # Every day at 12:00pm — follow-ups
    scheduler.add_job(
        send_followups,
        trigger=CronTrigger(hour=12, minute=0),
        id="followup_checker",
        replace_existing=True,
    )

    scheduler.start()
    print("[Scheduler] ✅ Started — reminders, briefings, nudges all active.")


def stop_scheduler():
    scheduler.shutdown()
