from pydantic import BaseModel
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from datetime import timedelta, timezone

from ..datamodels.user import User, UserSignUp
from ..database.database import getUserByName
from ..core.security import hashPassword, verifyPassword, createAccessToken, Token
from ..core.config import ACCESS_TOKEN_EXPIRE_TIME



router = APIRouter(tags=['auth'])

async def authenticateUser(username, password):
    user = await getUserByName(username)
    if user is None or user.disabled:
        verifyPassword(password,"")
        return False
    if not verifyPassword(password, user.hashed_password):
        return False

    return user
        


@router.get("/token")
async def getAccessToken(formData:Annotated[OAuth2PasswordRequestForm, Depends()]):
    user = await authenticateUser(formData.username, formData.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate":"Bearer"}
        )
    accessToken = createAccessToken(
        {"sub":user.user_id},timedelta(minutes=ACCESS_TOKEN_EXPIRE_TIME) 
    )

    return Token(accessToken, token_type="bearer")


@router.post("/users/signup")
async def signUp()

