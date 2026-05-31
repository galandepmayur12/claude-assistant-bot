from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.orm import ConversationORM, MessageORM
from app.repositories.base import BaseRepository


class ConversationRepository(BaseRepository[ConversationORM]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, ConversationORM)

    async def list_by_user(self, user_id: str) -> list[ConversationORM]:
        stmt = (
            select(ConversationORM)
            .where(
                ConversationORM.user_id == user_id,
                ConversationORM.is_deleted == False,  # noqa: E712
            )
            .order_by(ConversationORM.updated_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_with_messages(self, conversation_id: str) -> ConversationORM | None:
        stmt = (
            select(ConversationORM)
            .where(
                ConversationORM.id == conversation_id,
                ConversationORM.is_deleted == False,  # noqa: E712
            )
            .options(selectinload(ConversationORM.messages))
        )
        result = await self.session.execute(stmt)
        conv = result.scalar_one_or_none()
        if conv:
            conv.messages = [
                m for m in conv.messages if not m.is_deleted
            ]
            conv.messages.sort(key=lambda m: m.created_at)
        return conv

    async def create(
        self,
        user_id: str,
        title: str | None = None,
        assistant_profile_id: str | None = None,
        session_id: str | None = None,
    ) -> ConversationORM:
        conv = ConversationORM(
            user_id=user_id,
            title=title or "New Chat",
            assistant_profile_id=assistant_profile_id,
            session_id=session_id,
        )
        self.session.add(conv)
        await self.session.flush()
        return conv


class MessageRepository(BaseRepository[MessageORM]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, MessageORM)

    async def list_by_conversation(
        self, conversation_id: str, limit: int = 100
    ) -> list[MessageORM]:
        stmt = (
            select(MessageORM)
            .where(
                MessageORM.conversation_id == conversation_id,
                MessageORM.is_deleted == False,  # noqa: E712
            )
            .order_by(MessageORM.created_at)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create(
        self,
        conversation_id: str,
        role: str,
        content: str,
        execution_ms: int | None = None,
    ) -> MessageORM:
        msg = MessageORM(
            conversation_id=conversation_id,
            role=role,
            content=content,
            execution_ms=execution_ms,
        )
        self.session.add(msg)
        await self.session.flush()
        return msg

    async def soft_delete_last_assistant(self, conversation_id: str) -> MessageORM | None:
        stmt = (
            select(MessageORM)
            .where(
                MessageORM.conversation_id == conversation_id,
                MessageORM.role == "assistant",
                MessageORM.is_deleted == False,  # noqa: E712
            )
            .order_by(MessageORM.created_at.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        msg = result.scalar_one_or_none()
        if msg:
            msg.is_deleted = True
        return msg
