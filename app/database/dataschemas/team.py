from ..database import Base
from sqlalchemy import String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime,timezone

class Team(Base):
    """ teams table schema for sql lite """

    __tablename__ = "teams"
    
    
    team_name : Mapped[str] = mapped_column(String(100),nullable = False)
    team_id : Mapped[str] = mapped_column(primary_key = True,index = True)
    lead_id : Mapped[str] = mapped_column(String(100),nullable = False)
    slug : Mapped[str] = mapped_column(String(100),nullable = False,unique = True)
    description : Mapped[str] = mapped_column(String(1000),nullable = False)
    is_private : Mapped[bool] = mapped_column(Boolean,default = False)
    created_at:Mapped[datetime] = mapped[datetime] = mapped_column(DateTime, default=datetime.now(timezone.utc))
    updated_at:Mapped[datetime] = mapped[datetime] = mapped_column(DateTime, default=datetime.now(timezone.utc))

class Team_Members(Base):
    """ to store team members """

    __tablename__ = "team_members"

    team_id : Mapped[str] = mapped_column(String(100),nullable = False,Foreignkey = "teams.team_id")
    user_id : Mapped[str] = mapped_column(String(100),nullable = False)
    role : Mapped[str] = mapped_column(String(50),nullable = False)
    joined_at : Mapped[datetime] = mapped_column(DateTime,default = datetime.now(timezone.utc))

