from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Body, Path
from fastapi.security import OAuth2PasswordRequestForm
from datetime import timedelta

from ..datamodels.user import User, UserModify
from ..database.database import getUserByName, getUserById, modifyUser, disableUser
from ..core.security import hashPassword, verifyPassword, createAccessToken, Token
from .dependencies import *

router = APIRouter(tags=['user'])

UserIdDependence = Annotated[str, Path()]

@router.get("users/id/{user_id}", status_code=status.HTTP_200_OK,
            response_model_exclude=["user_id"])
def getUserId(
    user_id:UserIdDependence, 
    user:CurrentActiveUserDependence, # We need the user to be logged in before checking others' details
    db:DatabaseDependence):
    """Get user by given `user_id`
    
    Attributes:
        user_id : Path parameter containing the user_id of the user to get
        user : Injected Current User by token
        db : Injected Database Session
        
    Returns:
        User model containing all details of the user
        
    Raises:
        HTTPException : With 404 error if user does not exists or user is disabled
    """

    userGet = getUserById(db, user_id)
    if (not userGet) or userGet.disabled:
        raise HTTPException(status_code=404, detail="User not Found")

    return userGet

# users/id/{user_id} is defined above so that it is not taken as username here
@router.get("users/{username}", status_code=status.HTTP_200_OK,
            response_model_exclude=["user_id"])
def getUserName(
    username:Annotated[str, Path()], 
    user:CurrentActiveUserDependence, 
    db:DatabaseDependence):
    """Get user by given `username`
    
    Attributes:
        username : Path parameter containing the username of the user to get
        user : Injected Current User by token
        db : Injected Database Session
        
    Returns:
        User model containing all details of the user
        
    Raises:
        HTTPException : With 404 error if user does not exists or user is disabled
    """

    userGet = getUserByName(db, username)
    if (not userGet) or userGet.disabled:
        raise HTTPException(status_code=404, detail="User not Found")

    return userGet


#TODO : get users by query parameters
@router.get("users", status_code=status.HTTP_200_OK)
def getUsers(user:CurrentActiveUserDependence, db:DatabaseDependence):
    pass

@router.patch("users/{user_id}", status_code=status.HTTP_200_OK,
              response_model_exclude=["user_id"])
def patchUser(
    user_id:UserIdDependence,
    modifiedUser : Annotated[UserModify, Body()],
    currentUser:CurrentActiveUserDependence, 
    db: DatabaseDependence
    ):
    """User patches his own details. This cannot be used to modify other users details
    
    Attributes:
        user_id : Current User's user_id
        currentUser : Injected Current User by token
        db : Injected Database Session
        
    Returns:
        Modified user model
        
    Raises:
        HTTPException : 403 error if current user tries to modify anyone else's details
    """
    
    # Check the user is modifying himself
    if user_id != currentUser.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Current User cannot modify other user details"
        )

    updatedUser = modifyUser(db, currentUser, modifiedUser)

    return updatedUser

@router.delete("users/{user_id}", status_code=status.HTTP_204_NO_CONTENT,)
def patchUser(
    user_id:UserIdDependence,
    currentUser:CurrentActiveUserDependence, 
    db: DatabaseDependence
    ):
    """Deleting the user by disabling him without removing their detials from database

    Attributes:
        user_id : Current User's user_id
        currentUser : Injected Current User by token
        db : Injected Database Session
        
    Raises:
        HTTPException : 403 error if current user tries to delete different user
    """
    
    # Check the user is deleting himself
    if user_id != currentUser.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Current User cannot delete other user details"
        )

    disableUser(db, currentUser)

#TODO : Manage enabling user

#TODO : get folder structure
