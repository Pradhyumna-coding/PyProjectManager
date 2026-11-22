from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Body
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta
import json
from sqlalchemy.exc import IntegrityError

from ..datamodels.user import User, UserSignUp
from ..database.database import getUserByName, createUser
from ..core.security import createAccessToken, Token
from ..core.config import ACCESS_TOKEN_EXPIRE_TIME, BASE_USERS_FOLDER
from .dependencies import *



router = APIRouter(tags=['auth'])
        

@router.post("/token")
def getAccessToken(
    formData:Annotated[OAuth2PasswordRequestForm, Depends()],
    db:DatabaseDependence
    ):
    """Creates a login token for the user 
    
    Attributes:
        formData : Dependency Injection of the Form data passed over header
        db: Injected database

    Returns:
        Token with the access token created and bearer as token type as this uses JWT which is stateless

    Raises:
        HTTPException:  With 401 UNAUTHORIZED Error if the user does not exist on the database
    """
    user = authenticateUser(db, formData.username, formData.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate":"Bearer"}
        )
    accessToken = createAccessToken(
        {"sub":str(user.user_id)},timedelta(minutes=ACCESS_TOKEN_EXPIRE_TIME) 
    )

    return Token(access_token=accessToken, token_type="bearer")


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

    try:
        createdUser = createUser(db, user)
    except IntegrityError:
        # TODO : Separate which column is not given unique and give more responsive error
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Details already exist in database"
        )

    # Create the json file that stores the folder structure of the user
    userFilePath = BASE_USERS_FOLDER / f"user_{createdUser.user_id}.json"
    structure = {
        "root" : {
            "id" : "root",
            "name" : "Workspace",
            "items" : [],
            "folders" : []
        }
    }
    with open(userFilePath, "w", encoding="utf-8") as file:
        json.dump(structure, file) 

    accessToken = createAccessToken(
        {"sub":createdUser.user_id},timedelta(minutes=ACCESS_TOKEN_EXPIRE_TIME) 
    )

    return Token(access_token=accessToken, token_type="bearer")

    

