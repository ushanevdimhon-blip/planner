import logging

from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import verify_jwt_token, TokenExpiredError, TokenInvalidError
from app.core.db import get_db
from app.modules.users.models import User
from app.core.exceptions import AuthenticationError


security = HTTPBearer(auto_error=False)

logger = logging.getLogger(__name__)

async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    if credentials is None:
        raise AuthenticationError("Missing token")
    try:
        payload = verify_jwt_token(credentials.credentials)
    except TokenExpiredError:
        logger.info("Token expired: credentials=%s", credentials.credentials)
        raise AuthenticationError("Token expired")
    except TokenInvalidError:
        logger.info("Token invalid: credentials=%s", credentials.credentials)
        raise AuthenticationError("Invalid token")

    user_id = payload["sub"]
    user = await db.get(User, int(user_id), options=[selectinload(User.role)])
    if user is None:
        logger.warning("invalid user: sub=%s", payload["sub"])
        raise AuthenticationError("User not found")

    return user

DbSession = Annotated[AsyncSession, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]