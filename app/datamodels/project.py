from datetime import datetime
from typing import Annotated
 
from pydantic import BaseModel, ConfigDict, StringConstraints, model_validator
 
# Trimmed, 1-100 chars, letters/digits/space/dot/dash/underscore only.
ProjectName = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=100,
        pattern=r"^[A-Za-z0-9 ._-]+$",
    ),
]
 
 
class ProjectBase(BaseModel):
    """Fields shared by create and read schemas."""
 
    name: ProjectName
    description: str = ""
    is_private: bool = True
 
 
class ProjectCreate(ProjectBase):
    """Request body for POST /projects/createProject."""
 
 
class ProjectUpdate(BaseModel):
    """Request body for PATCH /projects/{projectSlug}. All fields optional.
 
    The slug is not editable: it is the URL and the repo folder name.
    """
 
    name: ProjectName | None = None
    description: str | None = None
    is_private: bool | None = None
 
    @model_validator(mode="after")
    def at_least_one_field(self):
        """Reject an empty update and explicit nulls."""
        sent = self.model_fields_set
        if not sent:
            raise ValueError("Send at least one field to update")
        for field in sent:
            if getattr(self, field) is None:
                raise ValueError(f"{field} cannot be null")
        return self
 
 
class ProjectRead(ProjectBase):
    """Response body for a project."""
 
    model_config = ConfigDict(from_attributes=True)
 
    id: str
    slug: str
    owner_user_id: str | None
    owner_team_id: str | None
    default_branch: str
    created_at: datetime
    updated_at: datetime