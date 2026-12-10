from datetime import datetime, timezone
from sqlalchemy import create_engine, select, insert, update, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy import create_engine, select, insert, update
from fastapi import HTTPException

from ..core.security import hashPassword
from ..core.config import DATABASE_URL
# User Models
from ..datamodels.user import User as UserPydantic
from ..datamodels.user import UserSignUp, UserInternal, UserModify
from .dataschemas.user import User as UserDb
# Team Models
from ..datamodels.team import *
from .dataschemas.team import Team as TeamDb
from .dataschemas.team import Team_Member as Team_MemberDb
# Project Models
from ..datamodels.project import *
from .dataschemas.project import Project as ProjectDb
# Task Models
from ..datamodels.tasks import TaskCreate, TaskModify, TaskStatus, TaskPriority
from ..datamodels.tasks import Task as TaskPydantic
from .dataschemas.task import Task as TaskDb


engine = create_engine(
    url = DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo = False
)

@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, conn_rec):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

SessionLocal = sessionmaker(autoflush=False, autocommit=False, bind=engine)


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

def getUserHashedPassword(db:Session, userId:str):
    """Returns Hashed password of the user stored in database
    
    Attributes:
        db : Database Session
        userId : User Id of the user whose password needs to be checked

    Returns:
        Hashed Password as a string
    """

    stmt = select(UserDb.hashed_password).where(UserDb.user_id==userId)
    hashedPassword = db.scalar(stmt)

    return hashedPassword

def changeUserPassword(db:Session, userId:str, newPassword:str):
    stmt = (update(UserDb)
        .where(UserDb.user_id==userId)
        .values(hashed_password = hashPassword(newPassword)))
    db.execute(stmt)
    db.commit()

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
    insertValues["hashed_password"] = hashPassword(user.password) # Hash the password and store
    insertValues["created_at"] = datetime.now(timezone.utc)

    try:
        stmt = insert(UserDb).values(**insertValues)

        db.execute(stmt)
        db.commit()
    except IntegrityError as e:
        db.rollback()
        raise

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

    try:
        stmt = (update(UserDb).where(UserDb.user_id == currentUser.user_id)
                .values(**updateValues).returning(UserDb))
        updatedUser = db.scalar(stmt)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise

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

def check_team_lead(db: Session, team_id: str, current_user):
    """Checks whether the logged-in user is the team lead."""

    team_db = db.get(TeamDb, team_id)

    if team_db is None:
        raise HTTPException(status_code=404, detail="Team does not exist")

    if team_db.team_lead_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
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
    test = db.get(TeamDb,team_id)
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

    try:
        stmt = insert(TeamDb).values(**insertValues)

        db.execute(stmt)
        db.commit()

        return Team_Info(**insertValues)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Team already exists or a database constraint was violated"
        )

def addMember(db:Session,team_id : str,member : Team_Members_Add):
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

    try:
        stmt = insert(Team_MemberDb).values(**insertValues)

        db.execute(stmt)
        db.commit()

        return Team_Members_Info(**insertValues)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Member already exists or a database constraint was violated"
        )

def patchTeam(db : Session,team_id : str,team : Team_Update):
    """ now directly updates values"""
    stmt = (update(TeamDb).where(TeamDb.team_id == team_id).values(**team).returning(TeamDb))
    updatedTeam = db.scalar(stmt)
    db.commit()
    return updatedTeam

def patchTeamMember(db:Session,team_id : str,user_id : str,member : Team_Member_Update):
    """ now updating the values"""
    stmt = (update(Team_MemberDb).where(Team_MemberDb.team_id == team_id,member.user_id == user_id).values(**member).returning(Team_MemberDb))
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

 
def createProject(db:Session, project:ProjectCreate):
    """Creates a new project row in the database
 
    Checking that the slug is free is done before, but a clash that happens
    in between is still caught by the unique slug column.
 
    Attributes:
        db : Database Session
        project : ProjectCreate model with name, description, is_private
        owner : User model of the logged in user, becomes the owner
        slug : Unique URL-safe name of the project
 
    Returns:
        ProjectRead model of the created project
 
    Raises:
        IntegrityError : if the slug is already taken (session is rolled back first)
    """
    now = datetime.now(timezone.utc)
 
    insertValues = project.model_dump()
    insertValues["created_at"] = now
    insertValues["updated_at"] = now
 
    try:
        stmt = insert(ProjectDb).values(**insertValues).returning(ProjectDb)
        createdProject = db.scalar(stmt)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise
 
    return ProjectRead.model_validate(createdProject)
 
 
def modifyProject(db:Session, currentProjectSlug:str, modifiedProject:ProjectUpdate):
    """Modify given project details
 
    Attributes:
        db : Database Session
        currentProject : ProjectRead model of the project to update
        modifiedProject : ProjectModify containing the fields to update, None if not to be changed
 
    Returns:
        ProjectRead model of the updated project
    """
    updateValues = modifiedProject.model_dump(exclude_none=True)
 
    stmt = (update(ProjectDb).where(ProjectDb.slug == currentProjectSlug)
            .values(**updateValues).returning(ProjectDb))
    updatedProject = db.scalar(stmt)
    db.commit()
 
    return ProjectRead.model_validate(updatedProject)
 
 
def deleteProjectDb(db:Session, projectSlug:str):
    """Deletes the project row from the database
 
    The git repository on disk has to be removed separately.
 
    Attributes:
        db : Database Session
        project : ProjectRead model of the project to delete
    """
    stmt = delete(ProjectDb).where(ProjectDb.slug == projectSlug)
    db.execute(stmt)
    db.commit()
 



##################################
# Tasks
##################################


def getTaskById(db: Session, task_id: str, project_id:str|None = None):
    stmt = select(TaskDb).where(TaskDb.task_id == task_id)

    if project_id:
        stmt = stmt.where(TaskDb.project_id == project_id)

    task = db.scalar(stmt)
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
        task = db.scalar(insert(TaskDb).values(**values).returning(TaskDb))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise

    return TaskPydantic.model_validate(task)


def modifyTask(db: Session, task_id: str, project_id: str, modifiedTask: TaskModify):
    values = modifiedTask.model_dump(exclude_none=True)
    if not values:
        return getTaskById(db, task_id, project_id)

    values["updated_at"] = datetime.now(timezone.utc)

    try:
        task = db.scalar(
            update(TaskDb)
            .where(
                TaskDb.task_id == task_id,
                TaskDb.project_id == project_id,
            )
            .values(**values)
            .returning(TaskDb)
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise

    return TaskPydantic.model_validate(task) if task is not None else None


def deleteTask(db: Session, task_id: str, project_id: str):
    stmt = (
        delete(TaskDb)
        .where(
            TaskDb.task_id == task_id,
            TaskDb.project_id == project_id,
        )
        .returning(TaskDb.task_id)
    )
    deleted_id = db.scalar(stmt)
    db.commit()

    return bool(deleted_id)

