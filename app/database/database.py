from datetime import datetime, timezone
from sqlalchemy import create_engine, select
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from ..datamodels.user import User as UserPydantic
from ..datamodels.user import UserSignUp, UserInternal
from dataschemas.user import User as UserDb

DATABASE_URL = "sqlite:///./manager.db"

engine = create_engine(
    url = DATABASE_URL,
    connect_args={"connect_same_thread": False},
    echo = False
)

SessionLocal = sessionmaker(autoflush=False, autocommit=False, bind=engine)

class Base(DeclarativeBase):
    pass

def getDb():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

##################################
# Users
##################################

def getUserById(db:Session, user_id:str):
    stmt = select(UserDb).where(UserDb.user_id == user_id)
    userDb = db.scalar(stmt)

    user = UserPydantic.model_validate(userDb)

    return user

def getUserByName(db:Session, username:str):
    stmt = select(UserDb).where(UserDb.username == username)
    userDb = db.scalar(stmt)

    user = UserInternal.model_validate(userDb)

    return user

# def createUser(db:Session, user:UserSignUp):
