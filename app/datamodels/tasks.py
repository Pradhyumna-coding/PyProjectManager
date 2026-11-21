from pydantic import BaseModel, Field, AwareDatetime, BeforeValidator
from typing import Annotated
from enum import Enum

from ..core.config import ensure_utc
from ..core.security import createUUID

class TaskStatus(str,Enum):
    COMPLETED="completed"
    IN_PROGRESS="in_progress"
    NOT_STARTED="not_started"
class TaskPriority(str,Enum):
    HIGH="high"
    MEDIUM="medium"
    LOW="low"

class TaskCreate(BaseModel):
    task_id:Annotated[str,Field(default_factory=createUUID)]
    project_id:Annotated[str,Field(min_lenght=1,max_lenght=100)]
    title:Annotated[str,Field(min_lenght=1,max_lenght=100)]
    description:Annotated[str,Field(min_lenght=1,max_lenght=100)]
    assigned_to:Annotated[str,Field(min_lenght=1,max_lenght=100)]
    priority : Annotated[TaskPriority, Field()]
    status : Annotated[TaskStatus, Field()]

class Task(BaseModel):
    task_id:Annotated[str,Field(min_lenght=1,max_lenght=100)]
    project_id:Annotated[str,Field(min_lenght=1,max_lenght=100)]
    title:Annotated[str,Field(min_lenght=1,max_lenght=100)]
    description:Annotated[str,Field(min_lenght=1,max_lenght=1000)]
    assigned_to:Annotated[str,Field(min_lenght=1,max_lenght=100)]
    created_at:Annotated[AwareDatetime, BeforeValidator(ensure_utc)]
    updated_at:Annotated[AwareDatetime, BeforeValidator(ensure_utc)]
    created_by:Annotated[str, Field(min_lenght=1,max_lenght=100)]
    priority : Annotated[TaskPriority, Field()]
    status : Annotated[TaskStatus, Field()]

class TaskModify(BaseModel):
    title:Annotated[str,Field(min_lenght=1,max_lenght=100)]
    description:Annotated[str,Field(min_lenght=1,maxlenght=1000)]
    assigned_to:Annotated[str,Field(min_lenght=1,max_lenght=100)]
    priority : Annotated[TaskPriority, Field()]
    status : Annotated[TaskStatus, Field()]