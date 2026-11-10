from fastapi import Depends, Header, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jwt.exceptions import InvalidTokenError
from typing import Annotated
from pydantic import AwareDatetime
from datetime import datetime, timezone

from ..core.security import decodeAccessToken, Token, TokenData
from ..datamodels.user import User
from ..database.database import getUserById

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")


async def getCurrentUser(token:Annotated[str, Depends(oauth2_scheme)]):
    credentialException = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credential",
        headers= {'WWW-Authenticate':"Bearer"}
    )

    try:
        data = decodeAccessToken(token)
        user_id =  data.get("sub")
        if user_id is None:
            raise credentialException
        tokenData = TokenData(user_id)
    except InvalidTokenError:
        raise credentialException

    #TODO
    user = getUserById(tokenData.user_id)

    if user is None:
        raise credentialException

    return user

async def getCurrentActiveUser(user:Annotated[User, Depends(getCurrentUser)]):
    if user.disabled:
        raise HTTPException(status_code=400, detail="Inactive User")
    return user
    