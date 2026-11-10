import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from datetime import timedelta, datetime, timezone
from pydantic import BaseModel

from .config import SECRET_KEY, HASHING_ALGORITHM


password_hash = PasswordHash.recommended()

def verifyPassword(plainPassword, hashedPassword):
    return password_hash.verify(plainPassword, hashedPassword)

def hashPassword(plainPassword):
    return password_hash.hash(plainPassword)


class Token(BaseModel):
    access_token : str
    token_type : str

class TokenData(BaseModel):
    user_id : str | None = None

def createAccessToken(data:dict,
                       expires_delta:timedelta = timedelta(minutes=30)):
    data.update({"exp": datetime.now(timezone.utc) + timedelta})

    return jwt.encode(data, key=SECRET_KEY, algorithm=HASHING_ALGORITHM)

def decodeAccessToken(token):
    return jwt.decode(token, SECRET_KEY, algorithms=[HASHING_ALGORITHM])