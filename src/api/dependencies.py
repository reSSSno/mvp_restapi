from collections.abc import AsyncIterator
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.core.database import session_factory
from src.core.security import decode_token
from src.models.user import Role, User
from src.utils.unit_of_work import UnitOfWork

bearer = HTTPBearer(auto_error=False)


async def get_uow() -> AsyncIterator[UnitOfWork]:
    async with session_factory() as session:
        uow = UnitOfWork(session)
        try:
            yield uow
        finally:
            await uow.rollback()


Uow = Annotated[UnitOfWork, Depends(get_uow)]


async def current_user(
    uow: Uow,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    error = HTTPException(401, "Invalid or missing token", headers={"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise error
    try:
        user_id = decode_token(credentials.credentials)
    except (jwt.PyJWTError, ValueError, TypeError, KeyError) as exc:
        raise error from exc
    user = await uow.users.get(user_id)
    if user is None:
        raise error
    return user


CurrentUser = Annotated[User, Depends(current_user)]


async def require_admin(user: CurrentUser) -> User:
    if user.role != Role.ADMIN:
        raise HTTPException(403, "Administrator role required")
    return user


AdminUser = Annotated[User, Depends(require_admin)]
