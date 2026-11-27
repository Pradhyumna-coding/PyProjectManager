from pydantic import BaseModel, Field, AwareDatetime, BeforeValidator, ConfigDict
from typing import Annotated

from ..core.config import ensure_utc
from ..core.security import createUUID


class User(BaseModel):
    """Pydantic Model for representing user"""
    model_config = ConfigDict(from_attributes=True)

    username : Annotated[str, Field(min_length=1, max_length=100)]
    fullname : Annotated[str, Field(min_length=1, max_length=100)]
    email : Annotated[str, Field(min_length=1, max_length=100, pattern="@")] # Email needs to have `@`
    user_id : Annotated[str, Field()]
    disabled : Annotated[bool, Field(default=False)]
    description : Annotated[str, Field(min_length=1, max_length=1000)]
    created_at : Annotated[AwareDatetime, BeforeValidator(ensure_utc)]


class UserSignUp(BaseModel):
    """Pydantic Model for representing user when he is signing in"""
    model_config = ConfigDict(from_attributes=True)

    user_id : Annotated[str, Field(default_factory=createUUID)] # Generate UUID as default
    username : Annotated[str, Field(min_length=1, max_length=100)]
    fullname : Annotated[str, Field(min_length=1, max_length=100)]
    email : Annotated[str, Field(min_length=1, max_length=100, pattern="@")]
    disabled : Annotated[bool, Field(default=False)]
    description : Annotated[str, Field(min_length=1, max_length=1000)]
    password : Annotated[str, Field(min_length=1, max_length=100)] # We need to get the plain password also
    # We remove created_at compared to `User` because they will be created on server

class UserModify(BaseModel):
    """Pydantic Model for representing user when they are modifying their details"""
    model_config = ConfigDict(from_attributes=True)

    # We will not allow modification of username once it is created so we do not accept it
    fullname : Annotated[str|None, Field(min_length=1, max_length=100)] = None
    email : Annotated[str|None, Field(min_length=1, max_length=100, pattern="@")] = None
    disabled : Annotated[bool|None, Field()] = None
    description : Annotated[str|None, Field(min_length=1, max_length=1000)] = None


class UserInternal(BaseModel):
    """Smaller user model for representing only essential data for internal use within functions"""
    model_config = ConfigDict(from_attributes=True)
    
    username : Annotated[str, Field(min_length=1, max_length=100)]
    user_id : Annotated[str, Field()]
    disabled : Annotated[bool, Field()]
    hashed_password : Annotated[str, Field()]

class PasswordChange(BaseModel):
    current_password: Annotated[str, Field(min_length=1, max_length=100)]
    new_password: Annotated[str, Field(min_length=1, max_length=100)]