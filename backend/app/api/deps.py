"""FastAPI dependencies."""

from typing import Annotated, Optional

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.orm import UserORM
from app.repositories.user_repository import UserRepository

DbSession = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user_optional(
    db: DbSession,
    authorization: Annotated[Optional[str], Header()] = None,
    x_user_id: Annotated[Optional[str], Header(alias="X-User-Id")] = None,
) -> Optional[UserORM]:
    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:]
        payload = decode_access_token(token)
        if payload and payload.get("sub"):
            repo = UserRepository(db)
            return await repo.get_by_id(payload["sub"])
    if x_user_id:
        repo = UserRepository(db)
        return await repo.get_by_id(x_user_id)
    return None


async def get_current_user(
    user: Annotated[Optional[UserORM], Depends(get_current_user_optional)],
) -> UserORM:
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return user
