from ..database import Base
from sqlalchemy import String, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime,timezone

class User(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(100), nullable=False)
    fullname: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(100),unique=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    description:Mapped[str] = mapped_column(String(1000))
    disabled:Mapped[Boolean] = mapped_column(Boolean,default=False)
    created_at:Mapped[datetime] = mapped_column(DateTime, default=datetime.now(timezone.utc))
        