from ..database import Base
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime,timezone

from ...datamodels.tasks import TaskPriority, TaskStatus
from project import _utcnow

class Task(Base):

    __tablename__="tasks"

    task_id:Mapped[str] = mapped_column(String(100),nullable=False, primary_key=True)
    project_id:Mapped[str] = mapped_column(ForeignKey("projects.project_id", ondelete="CASCADE"),nullable=False)
    title:Mapped[str] = mapped_column(String(100),nullabe=False)
    description:Mapped[str] = mapped_column(String(1000),nullable=False)
    assigned_to:Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="SET NULL"),nullable=True)
    created_at:Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at:Mapped[datetime] = mapped_column(DateTime(timezone=True), onupdate=_utcnow)
    created_by:Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="SET NULL"),nullabe=True)
    priority:Mapped[TaskPriority] = mapped_column(Enum(TaskPriority),nullable=False)
    status:Mapped[TaskStatus] = mapped_column(Enum(TaskStatus),nullable=False)


