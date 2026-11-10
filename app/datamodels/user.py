from pydantic import BaseModel, Field, AwareDatetime, BeforeValidator
from typing import Annotated
from ..core.config import ensure_utc


class User(BaseModel):
    username : Annotated[str, Field(min_length=1, max_length=100)]
    fullname : Annotated[str, Field(min_length=1, max_length=100)]
    email : Annotated[str, Field(min_length=1, max_length=100, pattern="@")]
    user_id : Annotated[str, Field()]
    disabled : Annotated[bool, Field(default=False)]
    description : Annotated[str, Field(min_length=1, max_length=1000)]
    created_at : Annotated[AwareDatetime, BeforeValidator(ensure_utc)]


class UserSignUp(User):
    password : Annotated[str, Field(min_length=1, max_length=100)]

class UserInternal(BaseModel):
    username : Annotated[str, Field(min_length=1, max_length=100)]
    user_id : Annotated[str, Field()]
    disabled : Annotated[bool, Field()]
    hashed_password : Annotated[str, Field()]

