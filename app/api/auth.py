from pydantic import BaseModel
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Body
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta, timezone
from sqlalchemy.orm import Session

from ..datamodels.user import User, UserSignUp, UserInternal
from ..database.database import getUserByName, getDb, createUser
from ..core.security import hashPassword, verifyPassword, createAccessToken, Token
from ..core.config import ACCESS_TOKEN_EXPIRE_TIME
from .dependencies import *



router = APIRouter(tags=['auth'])

def authenticateUser(username, password, db:DatabaseDependence):
    """Authenticates user with username and password

    Attributes:
        username : username of the user
        password : password entered by the user
        db : Injected Database

    Returns:
        UserInternal of the user if user exists, is active and the password is correct else returns False
    
    """
    user = getUserByName(db, username)
    if user is None or user.disabled:
        verifyPassword(password,"") # Run password hashing even if it is wrong to prevent Timing Attacks
        return False
    if not verifyPassword(password, user.hashed_password):
        return False

    return user
        


@router.get("/token")
def getAccessToken(formData:Annotated[OAuth2PasswordRequestForm, Depends()]):
    """Creates a login token for the user 
    
    Attributes:
        formData : Dependency Injection of the Form data passed over header

    Returns:
        Token with the access token created and bearer as token type as this uses JWT which is stateless

    Raises:
        HTTPException:  With 401 UNAUTHORIZED Error if the user does not exist on the database
    """
    user = authenticateUser(formData.username, formData.password)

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


@router.post("/users/signup", response_model_exclude=["password"]
             ,status_code=status.HTTP_201_CREATED)
def signUp(user:Annotated[UserSignUp, Body()], 
           db:DatabaseDependence):
    """Signs Up the user
    
    Attributes:
        user: All details of the user including username and password
        db : Injected Database

    Returns:
        Login token for the user. This makes sure the user need not login again after signing up
    """

    #TODO : Accept username and password seperately using OAuth2PasswordRequestForm
    
    # Make sure the user does not exist using username as usedId will be newly created
    existingUser = getUserByName(db, user.username)
    if existingUser:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User already exists"
        )

    createdUser = createUser(db, user)

    accessToken = createAccessToken(
        {"sub":createdUser.user_id},timedelta(minutes=ACCESS_TOKEN_EXPIRE_TIME) 
    )

    return Token(accessToken, token_type="bearer")

    

