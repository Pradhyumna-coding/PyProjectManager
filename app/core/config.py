from pydantic import AwareDatetime
from datetime import datetime, timezone

def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt

SECRET_KEY = "2359ce5f6aba38a50bd2dab24c0369a9fab990019a119e38b5bba8dc955dd9ab"
HASHING_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_TIME = 30