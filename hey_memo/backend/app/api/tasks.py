from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from pydantic import BaseModel
from datetime import datetime
from typing import Optional

from app.core.database import get_db
from app.models.task import Task, Priority, TaskStatus
from app.services.nlp_service import parse_user_input, answer_query
from app.services.whatsapp_service import (
    send_whatsapp_text,
    send_whatsapp_voice_note,
    build_confirmation_whatsapp,
)

router = APIRouter(prefix="/tasks", tags=["tasks"])


# ── Schemas ──────────────────────────────────────────────────────────────────

class AddTaskRequest(BaseModel):
    message: str                        # raw natural language from user
    send_whatsapp_confirmation: bool = True


class UpdateTaskRequest(BaseModel):
    status: Optional[str] = None        # "done" | "snoozed" | "pending"
    priority: Optional[str] = None
    remind_at: Optional[datetime] = None


class QueryRequest(BaseModel):
    question: str                       # e.g. "what's on my list today?"


# ── Endpoints ────────────────────────────────────────────────────────────────

@router.post("/add")
async def add_task(req: AddTaskRequest, db: AsyncSession = Depends(get_db)):
    """Parse natural language → create task → confirm via WhatsApp + voice."""

    parsed = await parse_user_input(req.message)

    # Parse remind_at from ISO string if present
    remind_at = None
    if parsed.get("remind_at"):
        try:
            remind_at = datetime.fromisoformat(parsed["remind_at"])
        except (ValueError, TypeError):
            remind_at = None

    task = Task(
        title=parsed.get("title", req.message[:60]),
        description=parsed.get("description", req.message),
        priority=Priority(parsed.get("priority", "medium")),
        category=parsed.get("category", "other"),
        remind_at=remind_at,
        is_memory=parsed.get("is_memory", False),
        location=parsed.get("location"),
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    confirmation_text = parsed.get(
        "confirmation_text", f"Got it! I have saved: {task.title}"
    )

    # Send WhatsApp confirmation (text + voice)
    if req.send_whatsapp_confirmation:
        wa_msg = build_confirmation_whatsapp(confirmation_text, task.to_dict())
        send_whatsapp_text(wa_msg)
        send_whatsapp_voice_note(confirmation_text)

    return {
        "task": task.to_dict(),
        "confirmation": confirmation_text,
    }


@router.get("/today")
async def get_today_tasks(db: AsyncSession = Depends(get_db)):
    """Return today's tasks + upcoming reminders sorted by priority."""
    from datetime import date, timedelta

    today_start = datetime.combine(date.today(), datetime.min.time())
    today_end = datetime.combine(date.today(), datetime.max.time())
    upcoming_end = today_end + timedelta(days=7)

    priority_order = {Priority.HIGH: 0, Priority.MEDIUM: 1, Priority.LOW: 2}

    result = await db.execute(
        select(Task).where(Task.status == TaskStatus.PENDING)
    )
    all_tasks = result.scalars().all()

    today_tasks = []
    upcoming_tasks = []
    memories = []

    for t in all_tasks:
        if t.is_memory:
            memories.append(t.to_dict())
        elif t.remind_at and today_start <= t.remind_at <= today_end:
            today_tasks.append(t.to_dict())
        elif t.remind_at and today_end < t.remind_at <= upcoming_end:
            upcoming_tasks.append(t.to_dict())
        elif not t.remind_at and not t.is_memory:
            today_tasks.append(t.to_dict())

    # Sort by priority
    today_tasks.sort(key=lambda x: priority_order.get(Priority(x["priority"]), 2))
    upcoming_tasks.sort(key=lambda x: x.get("remind_at") or "")

    return {
        "today": today_tasks,
        "upcoming": upcoming_tasks,
        "memories": memories,
    }


@router.get("/all")
async def get_all_tasks(db: AsyncSession = Depends(get_db)):
    """Return all tasks."""
    result = await db.execute(select(Task).order_by(Task.created_at.desc()))
    tasks = result.scalars().all()
    return [t.to_dict() for t in tasks]


@router.get("/search")
async def search_tasks(q: str, db: AsyncSession = Depends(get_db)):
    """Full-text search across title, description, location."""
    result = await db.execute(
        select(Task).where(
            or_(
                Task.title.ilike(f"%{q}%"),
                Task.description.ilike(f"%{q}%"),
                Task.location.ilike(f"%{q}%"),
                Task.category.ilike(f"%{q}%"),
            )
        )
    )
    tasks = result.scalars().all()
    return [t.to_dict() for t in tasks]


@router.patch("/{task_id}")
async def update_task(
    task_id: int, req: UpdateTaskRequest, db: AsyncSession = Depends(get_db)
):
    """Update status, priority, or remind_at of a task."""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    if req.status:
        task.status = TaskStatus(req.status)
    if req.priority:
        task.priority = Priority(req.priority)
    if req.remind_at:
        task.remind_at = req.remind_at

    await db.commit()
    await db.refresh(task)
    return task.to_dict()


@router.delete("/{task_id}")
async def delete_task(task_id: int, db: AsyncSession = Depends(get_db)):
    """Delete a task."""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    await db.delete(task)
    await db.commit()
    return {"deleted": True, "id": task_id}


@router.post("/query")
async def query_tasks(req: QueryRequest, db: AsyncSession = Depends(get_db)):
    """Answer natural language questions about tasks using Gemini AI."""
    result = await db.execute(select(Task))
    all_tasks = [t.to_dict() for t in result.scalars().all()]

    answer = await answer_query(req.question, all_tasks)
    return {"answer": answer}
