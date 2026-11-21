from ..database import Base
from sqlalchemy import String, Boolean, DateTime, and_
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime,timezone

from team import Team_Member, Team
from ...datamodels.team import TeamRole


class User(Base):
    """`users` table schema for sqlalchemy"""

    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(100), nullable=False)
    fullname: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(100),unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False) # Store only `hashed_password` not plain
    description:Mapped[str] = mapped_column(String(1000))
    disabled:Mapped[bool] = mapped_column(Boolean,default=False) # If the user is active or not
    created_at:Mapped[datetime] = mapped_column(DateTime(timezone=True))
        