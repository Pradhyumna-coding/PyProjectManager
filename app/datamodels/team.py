from pydantic import BaseModel, Field, AwareDatetime, BeforeValidator
from typing import Annotated
from ..core.config import ensure_utc
from ..core.security import createUUID
from pydantic import ConfigDict

class Team_Info(BaseModel):
    """ Pydantic model for Team Full info """
    
    """ allows reading of pydantic models using dot operator"""
    model_config = ConfigDict(from_attributes=True)
    
    team_name : Annotated[str,Field(min_length = 1,max_length = 100)]
    team_id : Annotated[str,Field()]
    slug : Annotated[str,Field(min_length = 1,max_length = 100)]
    team_lead_id : Annotated[str,Field(min_length = 1,max_length = 100)]
    description : Annotated[str,Field(min_length = 1,max_length = 1000)]
    created_at : Annotated[AwareDatetime, BeforeValidator(ensure_utc)]
    created_by : Annotated[str,Field()]

    
class Team_Create(BaseModel):
    """ Pydantic model for creating team """
    
    team_name : Annotated[str,Field(min_length = 1,max_length = 100)]
    slug : Annotated[str,Field(min_length = 1,max_length = 100)]
    description : Annotated[str,Field(min_length = 1,max_length = 1000)]

class Team_Members(BaseModel):
    """ Pydantic model for adding team members """
    
    user_id : Annotated[str,Field(min_length = 1,max_length = 100)]
    role : Annotated[str,Field(min_length = 1,max_length = 50)]

class Team_Members_Info(Team_Members):
    """ Pydantic model for team members info """
    
    """ allows reading of pydantic models using dot operator"""
    model_config = ConfigDict(from_attributes=True)

    id : Annotated[str,Field()]
    team_id : Annotated[str,Field(min_length = 1,max_length = 100)]
    joined_at : Annotated[AwareDatetime, BeforeValidator(ensure_utc)]

