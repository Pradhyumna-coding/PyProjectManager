from fastapi import Depends, HTTPException, status, Path, Request
from fastapi.security import OAuth2PasswordBearer, HTTPBasic, HTTPBasicCredentials
from jwt.exceptions import InvalidTokenError, ExpiredSignatureError
from typing import Annotated
from sqlalchemy.orm import Session
import uuid 
from pygit2 import Repository
from pathlib import Path as FilePath

from ..core.security import decodeAccessToken, TokenData, verifyPassword
from ..database.database import getUserByName, getUserById, getDb, getProjectBySlug, getTeamRole, getUserHashedPassword
from ..datamodels.user import User
from ..datamodels.project import ProjectRead
from ..datamodels.team import TeamRole
from app.core.config import BASE_PROJECTS_FOLDER
from ..git_services.git_service import getRepo

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")

DatabaseDependence = Annotated[Session, Depends(getDb)]
"""Dependency Injection for injecting the database into a function"""

def authenticateUser(db, username, password):
    """Authenticates user with username and password
    If the user is diabled or does not exists it returns False
    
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
    
    hashedPassword = getUserHashedPassword(db, user.user_id)
    if not verifyPassword(password, hashedPassword):
        return False

    return user

def getCurrentUser(token:Annotated[str, Depends(oauth2_scheme)], 
                   db:DatabaseDependence):
    """Function to get the user who sent the request from JWT token
    
    Attributes:
        token : Token sent in the request header
        db : Injected Database

    Returns:
        User model of the user from database if they exist and the token is valid

    Raises:
        HTTPException : With 401 UNAUTHORIZED error 
            if token cannnot be decoded, the user_id is invalid, user_id or the user does not exist.  
        HTTPException : With 401 UNAUTHORIZED error - "Expired Token" if the token has expired.
    """
    credentialException = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credential",
        headers= {'WWW-Authenticate':"Bearer"}
    )


    try:
        data = decodeAccessToken(token)
        user_id =  data.get("sub") # sub stores the user_id, as per standard paractice
        expire_time = data.get("exp") # exp stores the time the token expires

        if user_id is None:  # We do not need to check exp time as it is managed by jwt.decode()
            raise credentialException

        user_id = str(uuid.UUID(user_id))
        
        tokenData = TokenData(user_id=user_id)
    except ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Expired Token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except (InvalidTokenError, ValueError): #If jwt is not able to decode token it will raise this error
        # We raise a more understandble error else it would just be a server error, it also makes sure our server does not crash
        raise credentialException 

    #Check user actually exists in our database
    user = getUserById(db, tokenData.user_id)

    if (user is None) or user.disabled:
        raise credentialException

    return user
CurrentUserDependence = Annotated[User, Depends(getCurrentUser)]
"""Dependency Injection for injection the User into a function"""

def getCurrentActiveUser(user:CurrentUserDependence):
    """Function to get the user who sent the request from JWT token adn making sure he is active
    Uses getCurrentUser but just makes sure user is not disabled

    Attributes:
        user : User injected by getCurrentUser
    
    Returns:
        The same user if he is not disabled

    Raises:
        HTTPException : With 400 error code, if the user is disabled

    """
    if user.disabled:
        raise HTTPException(status_code=400, detail="Inactive User")
    return user
CurrentActiveUserDependence = Annotated[User,Depends(getCurrentActiveUser)]
"""Dependency Injection for injection the User into a function only if he is active"""

def getProjectDep(db:DatabaseDependence,projectSlug:Annotated[str, Path()]):
    """Function to inject the project from project slug in url path
    
    Attributes:
        projectSlug : Project slug of project to search for
        
    Returns:
        ProjectRead model of the project in the database
        
    Raises:
        HTTPException : With 404 Not found error if the project does not exist
    """


    project = getProjectBySlug(db, projectSlug)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )

    return project
ProjectDependence = Annotated[ProjectRead, Depends(getProjectDep)]
"""Depedency Injection for injecting the project from project slug in url"""



httpSecurity =  HTTPBasic(auto_error=False)

async def getGitUser(db:DatabaseDependence,request:Request):
    """Authenticator for git users.\n
    This is used when user uses `git` to communicate with the server as git does not use JWT tokens.\n
    `git` uses HTTP Basics to send the user and password that is verified.
    However if the username or password are wrong or do not exist it raises an HTTP Exception with "WWW-Authenticate" header so that git can ask user to login.\n
    We use fastApi's HTTPBasic to parse the raw request and give the credentials


    Attributes:
        request : The raw request sent to the server

    Returns:
        User model containg all the details of the user

    Raises:
        HTTPException:  With 401 UNAUTHORIZED error if the username or password are wrong    
    """
    unauthorizedError = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid username or password",
        headers={"WWW-Authenticate": 'Basic realm="Git"'} #Specific header required to tell git to ask user to login
    )

    credentials = await httpSecurity(request)
    if not credentials:
        raise unauthorizedError

    user = authenticateUser(db,credentials.username, credentials.password)
    if not user:
        raise unauthorizedError        

    return user
CurrentGitUserDependence = Annotated[User, Depends(getGitUser)]
"""Dependency Injection for Injecting user from Git header"""

def getUserProjectAccess(db:Session, project:ProjectRead, userId:str):
    """Function to get a user's level of access to a project. \n
    Returns a tuple containing if the user has access and the access level. \n
    NOTE: It does not check if the project is private or public which must be done seperately. \n
    If the project is owned by the user returns (True, `TeamRole.LEAD`).
    If the project is owned by a team returns the access and team role of the user.
    
    Attributes:
        db : Database session
        project : The project of which access has to be accessed
        userId : User id of the user 

    Returns:
        Tuple (hasAccess, teamRole)\n
        If the user does not have access gives (False, `TeamRole.DEFAULT`).
    """

    if project.owner_user_id:
        if (project.owner_user_id==userId):
            return (True, TeamRole.LEAD)
        else:
            return (False, TeamRole.DEFAULT)

    userRole = getTeamRole(db, project.owner_team_id, userId)
    if not userRole:
        return (False, TeamRole.DEFAULT)
    else:
        return (True, userRole)


def getProjectAccessDep(
    db:DatabaseDependence, 
    project:ProjectDependence, 
    currentUser:CurrentActiveUserDependence):
    hasAccess, userRole = getUserProjectAccess(db, project, currentUser.user_id)
    
    if (project.is_private) and (not hasAccess):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Current User cannot access the project"
        )

    return (hasAccess, userRole)
UserProjectAccessDependence = Annotated[tuple[bool, TeamRole], Depends(getProjectAccessDep)]


def repoPath(slug: str) -> FilePath:
    """Return the bare repo path: storage/projects/<slug>.git."""
    return BASE_PROJECTS_FOLDER / f"{slug}.git"

def getRepoFromSlug(
    project:ProjectDependence, 
    accessLevel:UserProjectAccessDependence,
    ):
    path = repoPath(project.slug)
    if not path.exists():
        raise HTTPException(
            status_code = status.HTTP_404_NOT_FOUND,
            detail="Project repository not found"
        )

    with getRepo(path) as repo:
        yield repo
RepositoryDependence = Annotated[Repository, Depends(getRepoFromSlug)]
