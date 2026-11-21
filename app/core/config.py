from pydantic import AwareDatetime
from datetime import datetime, timezone
import os
from dotenv import load_dotenv
from pathlib import Path

def ensure_utc(dt: datetime) -> datetime:
    """Makes sure all datetime used is in UTC timezone
    
    Attributes:
        dt : Datetime object

    Returns: 
        The same dt object making sure it is in UTC timezone if timezone does not exist
    """
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt

load_dotenv() # Load the variables from .env file

SECRET_KEY = os.getenv("SECRET_KEY")
"""Secret Key for hasing password loaded from .env file"""
HASHING_ALGORITHM = "HS256"
"""Hasing Algorithm for password hasing"""
ACCESS_TOKEN_EXPIRE_TIME = 30
"""Time for which the access token remains active"""

DATABASE_URL = "sqlite:///./manager.db"

# Folders
BASE_FOLDER:Path = Path(__file__).resolve().parents[2]
STORAGE_FOLDER:Path = BASE_FOLDER / "storage"
BASE_USERS_FOLDER:Path = STORAGE_FOLDER / "users"
BASE_PROJECTS_FOLDER:Path = STORAGE_FOLDER / "projects"

BASE_USERS_FOLDER.mkdir(parents=True, exist_ok=True)
BASE_PROJECTS_FOLDER.mkdir(parents=True, exist_ok=True)