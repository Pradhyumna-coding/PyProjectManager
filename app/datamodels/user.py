from pydantic import BaseModel, Field, AwareDatetime, BeforeValidator
from typing import Annotated
from ..core.config import ensure_utc
from ..core.security import createUUID


class User(BaseModel):
    """Pydantic Model for representing user"""
    username : Annotated[str, Field(min_length=1, max_length=100)]
    fullname : Annotated[str, Field(min_length=1, max_length=100)]
    email : Annotated[str, Field(min_length=1, max_length=100, pattern="@")] # Email needs to have `@`
    user_id : Annotated[str, Field()]
    disabled : Annotated[bool, Field(default=False)]
    description : Annotated[str, Field(min_length=1, max_length=1000)]
    created_at : Annotated[AwareDatetime, BeforeValidator(ensure_utc)]


class UserSignUp(BaseModel):
    """Pydantic Model for representing user when he is signing in"""
    user_id : Annotated[str, Field(default_factory=createUUID)] # Generate UUID as default
    username : Annotated[str, Field(min_length=1, max_length=100)]
    fullname : Annotated[str, Field(min_length=1, max_length=100)]
    email : Annotated[str, Field(min_length=1, max_length=100, pattern="@")] # Email needs to have `@`
    disabled : Annotated[bool, Field(default=False)]
    description : Annotated[str, Field(min_length=1, max_length=1000)]
    password : Annotated[str, Field(min_length=1, max_length=100)] # We need to get the plain password also
    # We remove created_at compared to `User` because they will be created on server

class UserInternal(BaseModel):
    """Smaller user model for representing only essential data for internal use within functions"""
    username : Annotated[str, Field(min_length=1, max_length=100)]
    user_id : Annotated[str, Field()]
    disabled : Annotated[bool, Field()]
    hashed_password : Annotated[str, Field()]

