import jwt
from jwt.exceptions import InvalidTokenError
from pwdlib import PasswordHash
from datetime import timedelta, datetime, timezone
from pydantic import BaseModel
import uuid

from .config import SECRET_KEY, HASHING_ALGORITHM


password_hash = PasswordHash.recommended()

def verifyPassword(plainPassword, hashedPassword):
    """Verifies that given password is same as the given hasedPassword
    
    Attributes:
        plainPassword : Unhashed Password from the user
        hashedPassword : Hashed password stored in the database
        
    Returns:
        If the passwords are same applying the HASHING_ALGORITHM and SECRET_KEY
    """
    return password_hash.verify(plainPassword, hashedPassword)

def hashPassword(plainPassword):
    """Hashes given palin password
    
    Attributes:
        plainPassword : Unhashed Password
        
    Returns:
        Hashed password    
    """
    return password_hash.hash(plainPassword)


class Token(BaseModel):
    access_token : str
    token_type : str

class TokenData(BaseModel):
    user_id : str | None = None

def createAccessToken(
        data:dict,
        expires_delta:timedelta = timedelta(minutes=30)
    ):
    """Creates JWT access token for stateless access

    Attributes:
        data: The data to be encoded in the token along with expiration time
        expires_delta : Time after which token expires

    Returns:
        Encoded JWT Token which uses given data, expiring time along with `SECRET_KEY`, `HASHING_ALGORITHM`
    """
    data.update({"exp": datetime.now(timezone.utc) + expires_delta})

    return jwt.encode(data, key=SECRET_KEY, algorithm=HASHING_ALGORITHM)

def decodeAccessToken(token):
    """Decodes given JWT token
    
    Attributes:
        token : token in the header
    
    Returns:
        The data in the JWT token using `SECRET_KEY` and `HASHING_ALGORITHM`
    """
    return jwt.decode(token, SECRET_KEY, algorithms=[HASHING_ALGORITHM])

def createUUID():
    """Generates a random UUID to be used as ID in Database
    
    Returns:
        Randomly Generated UUID using `uuidv4`
    """
    return str(uuid.uuid4())