from ..database import Base
from sqlalchemy import String, Boolean, DateTime, ForeignKey, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime,timezone

from ...core.security import createUUID
from ...datamodels.team import TeamRole
from user import User

class Team(Base):
    """ teams table schema for sql lite """

    __tablename__ = "teams"

    
    team_name : Mapped[str] = mapped_column(String(100),nullable = False)
    team_id : Mapped[str] = mapped_column(primary_key = True)
    team_lead_id : Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="SET NULL"),nullable = True)
    slug : Mapped[str] = mapped_column(String(100),nullable = False,unique = True)
    description : Mapped[str] = mapped_column(String(1000),nullable = False)
    created_at:Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_by :Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True)

class Team_Member(Base):
    """ to store team members """

    __tablename__ = "team_members"
    
    
    id : Mapped[str] = mapped_column(primary_key=True)
    team_id : Mapped[str] = mapped_column(ForeignKey("teams.team_id", ondelete="CASCADE"),nullable = False, index=True)
    user_id : Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"),nullable = False, index=True)
    role : Mapped[TeamRole] = mapped_column(Enum(TeamRole), nullable = False)
    joined_at : Mapped[datetime] = mapped_column(DateTime(timezone=True))


    