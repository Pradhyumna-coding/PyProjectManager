from pydantic import BaseModel, Field, AwareDatetime, BeforeValidator
from typing import Annotated
from ..core.config import ensure_utc
from ..core.security import createUUID

class Team_Info(BaseModel):
    """ Pydantic model for Team Full info """

    team_id : Annotated[str,Field(default_factory=createUUID)]
    lead_id : Annotated[str,Field(min_length = 1,max_length = 100)]
    team_name : Annotated[str,Field(min_length = 1,max_length = 100)]
    slug : Annotated[str,Field(min_length = 1,max_length = 100)]
    description : Annotated[str,Field(min_length = 1,max_length = 1000)]
    is_private : Annotated[bool,Field(default = False)]
    created_at : Annotated[AwareDatetime, BeforeValidator(ensure_utc)]
    updated_at : Annotated[AwareDatetime, BeforeValidator(ensure_utc)]

class Team_Create(BaseModel):
    """ Pydantic model for creating team """
    
    lead_id : Annotated[str,Field(min_length = 1,max_length = 100)]
    team_name : Annotated[str,Field(min_length = 1,max_length = 100)]
    slug : Annotated[str,Field(min_length = 1,max_length = 100)]
    description : Annotated[str,Field(min_length = 1,max_length = 1000)]
    is_private : Annotated[bool,Field(default = False)]

class Team_Members(BaseModel):
    """ Pydantic model for adding team members """
    
    user_id : Annotated[str,Field(min_length = 1,max_length = 100)]
    team_id : Annotated[str,Field(min_length = 1,max_length = 100)]
    role : Annotated[str,Field(min_length = 1,max_length = 50)]

class Team_Members_Info(Team_Members):
    """ Pydantic model for team members info """
    
    joined_at : Annotated[AwareDatetime, BeforeValidator(ensure_utc)]

