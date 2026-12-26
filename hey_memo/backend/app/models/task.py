import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Enum as SAEnum
from app.core.database import Base


class Priority(str, enum.Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class TaskStatus(str, enum.Enum):
    PENDING = "pending"
    DONE = "done"
    SNOOZED = "snoozed"


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)           # e.g. "Client meeting"
    description = Column(String, nullable=True)      # full original text
    priority = Column(SAEnum(Priority), default=Priority.MEDIUM, nullable=False)
    status = Column(SAEnum(TaskStatus), default=TaskStatus.PENDING, nullable=False)
    remind_at = Column(DateTime, nullable=True)      # when to fire reminder
    category = Column(String, nullable=True)         # e.g. "work", "personal", "finance"
    location = Column(String, nullable=True)         # e.g. "blue bag" for stored items
    is_memory = Column(Boolean, default=False)       # True = stored item, False = task/reminder
    reminder_sent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "priority": self.priority.value if self.priority else None,
            "status": self.status.value if self.status else None,
            "remind_at": self.remind_at.isoformat() if self.remind_at else None,
            "category": self.category,
            "location": self.location,
            "is_memory": self.is_memory,
            "reminder_sent": self.reminder_sent,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
