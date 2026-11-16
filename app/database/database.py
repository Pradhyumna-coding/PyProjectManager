from datetime import datetime, timezone
from sqlalchemy import create_engine, select, insert, update
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from ..datamodels.user import User as UserPydantic
from ..datamodels.user import UserSignUp, UserInternal, UserModify
from dataschemas.user import User as UserDb
from ..core.security import hashPassword
from ..core.config import DATABASE_URL
from ..datamodels.team import *
from ..api.dependencies import *


engine = create_engine(
    url = DATABASE_URL,
    connect_args={"connect_same_thread": False},
    echo = False
)

SessionLocal = sessionmaker(autoflush=False, autocommit=False, bind=engine)

class Base(DeclarativeBase):
    """Base Class for all sqlalchemy schemas"""
    pass

def getDb():
    """Gives the local database session for any database task
    Used mostly as a dependency to inject the database for all requrired queries

    Returns:
        yields local database session 
        which should be closed later by calling the function again using next()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

##################################
# Users
##################################

def getUserById(db:Session, user_id:str):
    """Gives Datamodels.user.User from database matching given user id

    Attributes:
        db : Database Session
        user_id: User Id to be searched
    
    Returns:
        Datamodels.user.User of the user in database 
    """
    stmt = select(UserDb).where(UserDb.user_id == user_id)
    userDb = db.scalar(stmt)
    if not userDb:
        return None

    user = UserPydantic.model_validate(userDb)

    return user

def getUserByName(db:Session, username:str):
    """Gives Datamodels.user.User from database matching given username

    Attributes:
        db : Database Session
        username: Username to be searched
    
    Returns:
        Datamodels.user.User of the user in database 
    """
    stmt = select(UserDb).where(UserDb.username == username)
    userDb = db.scalar(stmt)
    if not userDb:
        return None

    user = UserPydantic.model_validate(userDb)

    return user


def createUser(db:Session, user:UserSignUp):
    """Creates new account for user in database
    
    Checking that user does not exist has ot be done before

    Attributes:
        db : Database Session
        user : UserSignUp model containing all details of the user along with password

    Returns:
        Datamodels.user.User model form of the user if created successfully
    """ 

    
    insertValues = user.model_dump(exclude=["password"])
    insertValues["hashed_passwinord"] = hashPassword(user.password) # Hash the password and store
    insertValues["created_at"] = datetime.now(timezone.utc)
    
    stmt = insert(UserDb).values(**insertValues)

    db.execute(stmt)
    db.commit()

    return UserPydantic(**insertValues)

def modifyUser(db:Session, currentUser:UserPydantic, modifiedUser:UserModify):
    """Modify given user details
    
    Attributes:
        db : Database Session
        user : User model containing user_id on which update happens
        modifiedUser : UserModify containing the fields to update and None if they are not to be modified
        
    Returns:
        Datamodels.user.User model containing updated user
    """

    updateValues =  modifiedUser.model_dump(exclude_none=True)
    if not updateValues:
        return currentUser

    stmt = (update(UserDb).where(UserDb.user_id == currentUser.user_id)
            .values(**updateValues).returning(UserDb))
    updatedUser = db.scalar(stmt)
    db.commit()

    return UserPydantic.model_validate(updatedUser)

def disableUser(db:Session, currentUser:UserPydantic,):
    """Disable given user
    
    Attributes:
        db : Database Session
        user : User model containing user_id which has to be disabled
    """
    stmt = (update(UserDb).where(UserDb.user_id == currentUser.user_id)
                .values({"disabled":True}).returning(UserDb))
    db.scalar(stmt)
    db.commit()

##################################
# Teams
##################################
def createTeam(db:Session,team:Team_Create,current_user:CurrentActiveUserDependence):
        """Creates new team in the database

        Attributes : 
        db : Database Session
        team : Team_Create model containing all details of the team

        Returns :
            Team_Info model of the team if created successfully
        """
        insertValues = team.model_dump()
        insertValues["team_lead_id"] = current_user.user_id
        insertValues["created_by"] = current_user.user_id
        insertValues["created_at"] = datetime.now(timezone.utc)
        


        
