from ..database import Base
from sqlalchemy import String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime,timezone

from ...core.security import createUUID



class Team(Base):
    """ teams table schema for sql lite """

    __tablename__ = "teams"
    
    
    team_name : Mapped[str] = mapped_column(String(100),nullable = False)
    team_id : Mapped[str] = mapped_column(primary_key = True,index = True,default = createUUID)
    team_lead_id : Mapped[str] = mapped_column(String(100),nullable = False)
    slug : Mapped[str] = mapped_column(String(100),nullable = False,unique = True)
    description : Mapped[str] = mapped_column(String(1000),nullable = False)
    created_at:Mapped[datetime] = mapped_column(DateTime, default=datetime.now(timezone.utc))

class Team_Members(Base):
    """ to store team members """

    __tablename__ = "team_members"
    
    
    id : Mapped[int] = mapped_column(primary_key=True,autoincrement=True)
    team_id : Mapped[str] = mapped_column(String(100),ForeignKey("teams.team_id"),nullable = False)
    user_id : Mapped[str] = mapped_column(String(100),ForeignKey("users.user_id"),nullable = False)
    role : Mapped[str] = mapped_column(String(50),nullable = False)
    joined_at : Mapped[datetime] = mapped_column(DateTime,default = datetime.now(timezone.utc))

