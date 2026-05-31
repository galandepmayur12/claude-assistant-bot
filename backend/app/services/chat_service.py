"""Chat orchestration — persist messages, invoke LLM provider, stream."""

import json
import time
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import generate_session_id
from app.models.orm import ClaudeExecutionORM
from app.providers.base import ExecutionOptions
from app.providers.claude_cli import ClaudeCLIProvider, cancel_execution
from app.repositories.conversation_repository import ConversationRepository, MessageRepository
from app.repositories.user_repository import UserRepository
from app.services.prompt_builder import PromptBuilder


class ChatService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.conv_repo = ConversationRepository(session)
        self.msg_repo = MessageRepository(session)
        self.user_repo = UserRepository(session)
        self.prompt_builder = PromptBuilder()
        self.provider = ClaudeCLIProvider()

    async def stream_response(
        self,
        conversation_id: str,
        user_id: str,
        content: str,
        session_id: str | None = None,
    ) -> AsyncIterator[dict]:
        conv = await self.conv_repo.get_with_messages(conversation_id)
        if not conv or conv.user_id != user_id:
            yield {"type": "error", "message": "Conversation not found"}
            return

        await self.user_repo.touch_last_active(user_id)

        user_msg = await self.msg_repo.create(conversation_id, "user", content)
        yield {"type": "typing", "active": True}

        settings = get_settings()
        profile = None
        if conv.assistant_profile_id:
            from app.models.orm import AssistantProfileORM

            profile = await self.session.get(AssistantProfileORM, conv.assistant_profile_id)

        prompt = await self.prompt_builder.build_for_chat(
            user_id=user_id,
            messages=conv.messages,
            user_message=content,
            profile=profile,
            default_system=settings.app_name,
        )

        sid = session_id or conv.session_id or generate_session_id()
        if not conv.session_id:
            conv.session_id = sid

        options = ExecutionOptions(conversation_id=conversation_id, session_id=sid, user_id=user_id)
        start = time.perf_counter()
        full_response: list[str] = []

        try:
            async for chunk in self.provider.execute_stream(prompt, options):
                full_response.append(chunk)
                yield {"type": "chunk", "content": chunk}

            elapsed = int((time.perf_counter() - start) * 1000)
            assistant_content = "".join(full_response) or "(No response from Claude CLI)"
            asst_msg = await self.msg_repo.create(
                conversation_id, "assistant", assistant_content, execution_ms=elapsed
            )

            self.session.add(
                ClaudeExecutionORM(
                    conversation_id=conversation_id,
                    message_id=asst_msg.id,
                    execution_ms=elapsed,
                    exit_code=0,
                )
            )
            await self.session.flush()

            yield {
                "type": "done",
                "message_id": asst_msg.id,
                "user_message_id": user_msg.id,
                "execution_ms": elapsed,
            }
        except Exception as e:
            yield {"type": "error", "message": str(e)}
        finally:
            yield {"type": "typing", "active": False}

    async def stop(self, session_id: str) -> bool:
        return await cancel_execution(session_id)

    async def regenerate(
        self, conversation_id: str, user_id: str
    ) -> AsyncIterator[dict]:
        conv = await self.conv_repo.get_with_messages(conversation_id)
        if not conv:
            yield {"type": "error", "message": "Not found"}
            return

        last_user = None
        for m in reversed(conv.messages):
            if m.role == "user" and not m.is_deleted:
                last_user = m
                break
        if not last_user:
            yield {"type": "error", "message": "No user message to regenerate from"}
            return

        await self.msg_repo.soft_delete_last_assistant(conversation_id)
        async for event in self.stream_response(
            conversation_id, user_id, last_user.content, conv.session_id
        ):
            yield event

    async def export_conversation(self, conversation_id: str, user_id: str) -> str:
        conv = await self.conv_repo.get_with_messages(conversation_id)
        if not conv or conv.user_id != user_id:
            return "{}"
        data = {
            "id": conv.id,
            "title": conv.title,
            "messages": [
                {"role": m.role, "content": m.content, "created_at": m.created_at.isoformat()}
                for m in conv.messages
            ],
        }
        return json.dumps(data, indent=2)
