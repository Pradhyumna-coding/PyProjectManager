from datetime import datetime, timezone
from sqlalchemy import create_engine, select, insert, update
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from sqlalchemy.exc import IntegrityError

from ..core.security import hashPassword
from ..core.config import DATABASE_URL
# User Models
from ..datamodels.user import User as UserPydantic
from ..datamodels.user import UserSignUp, UserInternal, UserModify
from dataschemas.user import User as UserDb
# Team Models
from ..datamodels.team import *
from .dataschemas.team import Team as TeamDb
from .dataschemas.team import Team_Member as Team_MemberDb
# Project Models
from ..datamodels.project import *
from dataschemas.project import Project as ProjectDb
# Task Models
from ..datamodels.tasks import TaskCreate, TaskModify, TaskStatus, TaskPriority
from ..datamodels.tasks import Task as TaskPydantic
from dataschemas.task import Task as TaskDb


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

def getUsers(
    db:Session, 
    username :str|None,
    email : str|None,
    fullname : str|None,
    n : int
    ):
    """Returns a list of User models applying given filters
    
    Attributes:
        db: Database Session,
        username : filter based on username
        email : filter based on email
        fullname : filter based on fullname
        n : Max numbers of rows to return

    Returns:
        List of Datamodels.user.User models after applying given filters and None if nothing was found
    """
    
    stmt = select(UserDb)

    if username:
        stmt = stmt.where(UserDb.username.ilike(f"{username}%"))
    if email:
        stmt = stmt.where(UserDb.email.ilike(f"{email}%"))
    if fullname:
        stmt = stmt.where(UserDb.fullname.ilike(f"{fullname}%"))

    users = db.scalars(stmt.limit(n)).all()

    return [UserPydantic.model_validate(user) for user in users]
    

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

def check_team_lead(db : Session,team_id : str,current_user):
    """ checker function if logged in user is a team_lead"""
    
    if(db.get(TeamDb,team_id).team_lead_id != current_user.user_id):
            return False
    
    return True

def getTeamRole(db:Session, teamId:str, userId:str):
    stmt = (
        select(Team_MemberDb.role)
        .where(
            Team_MemberDb.team_id == teamId,
            Team_MemberDb.user_id == userId
        )
    )

    role = db.scalar(stmt)

    return role

def getTeamById(db:Session,team_id : str):
    """ Gets back a team if team_id exist """
    test = team_id in db.get(TeamDb,team_id)
    if test is None:
        return None
    else:
        return test

def createTeam(db:Session,team:Team_Create,current_user):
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

        stmt = select(TeamDb).values(**insertValues)
        db.execute(stmt)
        db.commit()
        return Team_Info(**insertValues)

def addMember(db:Session,team_id : str,member : Team_Members_Add,current_user):
    """Add a new member in the team
    
    Attributes :
    db : Database Session
    Team_Members_Add containing required to add a team member

    Return :
    team member info and succcess code

    """
    insertValues = member.model_dump()
    insertValues["team_id"] = team_id
    insertValues["joined_at"] = datetime.now(timezone.utc)

    stmt = select(Team_MemberDb).values(**insertValues)
    db.execute(stmt)
    db.commit()
    return Team_Members_Info(**insertValues)

def patchTeam(db : Session,team_id : str,team : Team_Info,current_user):
    """Changes partial information about team returns the modified team """
    newTeam = team.model_dump(exclude_none=True)

    """ now directly updates values"""
    stmt = (update(UserDb).where(TeamDb.team_id == team_id).values(**newTeam).returning(UserDb))
    updatedTeam = db.scalar(stmt)
    db.commit()
    return updatedTeam

def patchTeamMember(db:Session,team_id : str,member : Team_Members_Info):
    """Changes partial information about team member and returns the modified team member"""
    newMember = member.model_dump(exclude_none=True)

    """ now updating the values"""
    stmt = (update(Team_MemberDb).where(Team_MemberDb.team_id == team_id).values(**newMember).returning(Team_MemberDb))
    updatedMember = db.scalar(stmt)
    db.commit()
    return updatedMember



##################################
# Projects
##################################

def getProjectBySlug(db:Session, projectSlug:str):
    """Gives Project from database matching given slug

    Attributes:
        db : Database Session
        projectSlug: Unique Project Slug to be searched
    
    Returns:
        ProjectRead model of the project in database 
    """
    stmt = select(ProjectDb).where(ProjectDb.slug == projectSlug)
    projectDb = db.scalar(stmt)
    if not projectDb:
        return None

    project = ProjectRead.model_validate(projectDb)

    return project

def getProjectById(db:Session, projectId:str):
    """Gives Project from database matching given id

    Attributes:
        db : Database Session
        projectId: Id in the database of the Project to be searched
    
    Returns:
        ProjectRead model of the project in database 
    """
    stmt = select(ProjectDb).where(ProjectDb.project_id == projectId)
    projectDb = db.scalar(stmt)
    if not projectDb:
        return None

    project = ProjectRead.model_validate(projectDb)

    return project





##################################
# Tasks
##################################


def getTaskById(db: Session, task_id: str):
    task = db.scalar(select(TaskDb).where(TaskDb.task_id == task_id))
    return TaskPydantic.model_validate(task) if task is not None else None


def getTasks(
    db: Session,
    project_id: str | None = None,
    assigned_to: str | None = None,
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
):
    stmt = select(TaskDb)

    if project_id is not None:
        stmt = stmt.where(TaskDb.project_id == project_id)
    if assigned_to is not None:
        stmt = stmt.where(TaskDb.assigned_to == assigned_to)
    if status is not None:
        stmt = stmt.where(TaskDb.status == status)
    if priority is not None:
        stmt = stmt.where(TaskDb.priority == priority)

    return [
        TaskPydantic.model_validate(task)
        for task in db.scalars(stmt).all()
    ]


def createTask(db: Session, task: TaskCreate, created_by: str):
    values = task.model_dump()
    now = datetime.now(timezone.utc)
    values.update({
        "created_by": created_by,
        "created_at": now,
        "updated_at": now,
    })

    try:
        db.execute(insert(TaskDb).values(**values))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise

    return getTaskById(db, task.task_id)


def modifyTask(db: Session, task_id: str, modifiedTask: TaskModify):
    values = modifiedTask.model_dump(exclude_none=True)
    if not values:
        return getTaskById(db, task_id)

    values["updated_at"] = datetime.now(timezone.utc)

    try:
        task = db.scalar(
            update(TaskDb)
            .where(TaskDb.task_id == task_id)
            .values(**values)
            .returning(TaskDb)
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise

    return TaskPydantic.model_validate(task) if task is not None else None


def deleteTask(db: Session, task_id: str):
    task = db.get(TaskDb, task_id)
    if task is None:
        return None

    db.delete(task)
    db.commit()
    return True

