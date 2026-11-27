from typing import Annotated, Any
from fastapi import APIRouter, HTTPException, status, Body, Path, Query
import json

from ..datamodels.user import UserModify,User, PasswordChange
from ..database.database import *
from ..core.config import *
from .dependencies import *

router = APIRouter(tags=['user'])

UserIdDependence = Annotated[str, Path()]

# Endpoints to get user details
#TODO : in user dataschema make username unique not fullname

@router.get("/users/me", response_model=User,
    response_model_exclude=["hashed_password"])
def getCurrentUserEndpoint(user:CurrentActiveUserDependence):
    return user

@router.patch("/users/me/password", status_code=status.HTTP_204_NO_CONTENT)
def changePassword(
    payload: Annotated[PasswordChange, Body()],
    currentUser: CurrentActiveUserDependence,
    db: DatabaseDependence,
):
    hashedOldPassword = getUserHashedPassword(db, currentUser.user_id)
    if not verifyPassword(payload.current_password, hashedOldPassword):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect",
        )

    changeUserPassword(db, currentUser.user_id, payload.new_password)

# Get user by user_id
@router.get("/users/id/{user_id}", status_code=status.HTTP_200_OK, response_model=User,
            response_model_exclude=["hashed_password"])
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

# Get user by username
# users/id/{user_id} is defined above so that it is not taken as username here
@router.get("/users/{username}", status_code=status.HTTP_200_OK, response_model=User,
            response_model_exclude=["user_id", "hashed_password"])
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



@router.get("/users", status_code=status.HTTP_200_OK, response_model=list[User],
            response_model_exclude=[ "hashed_password"])
def getUsersFilter(
    currentUser:CurrentActiveUserDependence, 
    db:DatabaseDependence,
    username : Annotated[str|None, Query()] = None,
    email : Annotated[str|None, Query(pattern="@")] = None,
    fullname : Annotated[str|None, Query()] = None,
    n : Annotated[int, Query(le=10)] = 10
    ):
    """Get users details with queries
    Filter the users using username, email, fullname
    and get max of n users with n<=10

    Attributes:
        currentUser: Injected Current User by token
        db: Injected Database Session,
        username : Optional query to filter based on username
        email : Optional query to filter based on email
        fullname : Optional query to filter based on fullname
        n : Max numbers of rows to return which can be maximum of 10

    Returns:
        List of `User`s with all their details
    """

    users = getUsers(db, username, email, fullname, n)

    return users



# Modify user details
@router.patch("/users/{user_id}", status_code=status.HTTP_200_OK, response_model=User,
            response_model_exclude=["hashed_password"])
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

    try:
        updatedUser = modifyUser(db, currentUser, modifiedUser)
    except IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already exists"
            )

    return updatedUser


# Manage user disabling and enabling
@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT,)
def deleteUserEndpoint(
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


# User Folder structure management

# Get user folder structure
@router.get("/users/{user_id}/folders", status_code=status.HTTP_200_OK)
def getFolderStructure(
    user_id:UserIdDependence, 
    currentUser:CurrentActiveUserDependence
    ):
    """Get the entire folder structure of the given user
    Returns the entire json file containing the folders and links the user has created

    Attributes:
        user_id : user_id of the user whoose Folder structure is required
        currentUser : Injected Current User by token

    Returns:
        Json of the folders and links

    Raises:
        HTTPException : 403 error if current user tries to access different users folders
    """

    # Check the user is deleting himself
    if user_id != currentUser.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Current User cannot access other users folder structure"
        )

    userFilePath = BASE_USERS_FOLDER / f"user_{currentUser.user_id}.json"
    with open(userFilePath, "r", encoding="utf-8") as file:
        structure = json.load(file)

    return structure

# Update entire folder structure
@router.put("/users/{user_id}/folders", status_code=status.HTTP_200_OK)
def putFolderStructure(
    user_id:UserIdDependence, 
    currentUser:CurrentActiveUserDependence,
    structure : Annotated[dict[str, Any], Body()]
    ):
    """Change the entire folder structure of the given user

    Attributes:
        user_id : user_id of the user whoose Folder structure is to be changed
        currentUser : Injected Current User by token
        structure : New structure in Json format

    Raises:
        HTTPException : 403 error if current user tries to access different users folders
    """

    # Check the user is deleting himself
    if user_id != currentUser.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Current User cannot access other users folder structure"
        )

    userFilePath = BASE_USERS_FOLDER / f"user_{currentUser.user_id}.json"
    with open(userFilePath, "w", encoding="utf-8") as file:
        json.dump(structure, file)