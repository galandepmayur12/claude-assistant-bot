from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.orm import UserORM
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[UserORM]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, UserORM)

    async def get_by_email(self, email: str) -> UserORM | None:
        stmt = select(UserORM).where(
            UserORM.email == email,
            UserORM.is_deleted == False,  # noqa: E712
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(
        self,
        name: str,
        email: str,
        role: str = "guest",
        password_hash: str | None = None,
        assistant_profile_id: str | None = None,
    ) -> UserORM:
        user = UserORM(
            name=name,
            email=email,
            role=role,
            password_hash=password_hash,
            assistant_profile_id=assistant_profile_id,
            last_active=datetime.now(timezone.utc),
        )
        self.session.add(user)
        await self.session.flush()
        return user

    async def touch_last_active(self, user_id: str) -> None:
        user = await self.get_by_id(user_id)
        if user:
            user.last_active = datetime.now(timezone.utc)
