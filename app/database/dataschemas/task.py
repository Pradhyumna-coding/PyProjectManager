from ..database import Base
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime,timezone

from ...datamodels.tasks import TaskPriority, TaskStatus

class Task(Base):

    __tablename__="tasks"

    task_id:Mapped[str]= mapped_column(String(100),nullable=False)
    project_id:Mapped[str]= mapped_column(String(100),nullable=False)
    title:Mapped[str]= mapped_column(String(100),nullabe=False)
    description:Mapped[str]=mapped_column(String(1000),nullable=False)
    assigned_to:Mapped[str]=mapped_column(String(100),nullable=False)
    created_at:Mapped[datetime]=mapped_column(DateTime)
    updated_at:Mapped[datetime]=mapped_column(DateTime)
    created_by:Mapped[str]=mapped_column(ForeignKey("users.user_id"),nullabe=False)
    priority:Mapped[TaskPriority]=mapped_column(Enum(TaskPriority),nullable=False)
    status:Mapped[TaskStatus]=mapped_column(Enum(TaskStatus),nullable=False)


