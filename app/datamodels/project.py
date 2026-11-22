from typing import Annotated
from pydantic import BaseModel, AwareDatetime, StringConstraints, model_validator, Field, BeforeValidator, ConfigDict

from ..core.config import ensure_utc
from ..core.security import createUUID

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
    model_config = ConfigDict(from_attributes=True)
 
    project_name: ProjectName
    description: Annotated[str, Field(min_length=1, max_length=1000)]
    is_private: Annotated[bool, Field()] = True
    owner_user_id: Annotated[str|None, Field()] = None
    owner_team_id: Annotated[str|None, Field()] = None
    slug : Annotated[str, Field()]


    @model_validator(mode="after")
    def verifyOwner(self):
        """Verify that only one of `owner_user_id` or `owner_team_id` is defined"""

        if self.owner_team_id and self.owner_user_id:
            raise ValueError("Only one of owner_team_id or owner_user_id should be defined not both")
        elif not (self.owner_user_id or self.owner_team_id):
            raise ValueError("Only one of owner_team_id or owner_user_id should be defined , None defined")

        return self
 
 
class ProjectCreate(ProjectBase):
    """Request body for POST /projects/createProject."""
    model_config = ConfigDict(from_attributes=True)

    project_id: Annotated[str, Field(default_factory=createUUID)]
    default_branch : Annotated[str, Field(max_length=100)] = "main"

class ProjectUpdate(BaseModel):
    """Request body for PATCH /projects/{projectSlug}. All fields optional.
 
    The slug is not editable: it is the URL and the repo folder name.
    """
    model_config = ConfigDict(from_attributes=True)
 
    project_name: ProjectName | None = None
    description: Annotated[str|None, Field(min_length=1, max_length=1000)] = None
    is_private: Annotated[bool, Field()] = True
    owner_user_id: Annotated[str|None, Field()] = None
    owner_team_id: Annotated[str|None, Field()] = None
    default_branch : Annotated[str|None, Field()] = None
 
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
    
    @model_validator(mode="after")
    def verifyOwner(self):
        """Verify that only one of `owner_user_id` or `owner_team_id` is defined"""

        if self.owner_team_id and self.owner_user_id:
            raise ValueError("Only one of owner_team_id or owner_user_id should be defined not both")
        elif not (self.owner_user_id or self.owner_team_id):
            raise ValueError("Only one of owner_team_id or owner_user_id should be defined , None defined")
        return self
  
 
class ProjectRead(ProjectBase):
    """Response body for a project."""
    model_config = ConfigDict(from_attributes=True)
 
    project_id: Annotated[str, Field()]
    default_branch: Annotated[str, Field()]
    created_at: Annotated[AwareDatetime, BeforeValidator(ensure_utc)]
    updated_at: Annotated[AwareDatetime, BeforeValidator(ensure_utc)]