from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse

from app.api.deps import DbSession, get_current_user
from app.core.security import generate_session_id
from app.models.orm import UserORM
from app.models.schemas import (
    ConversationCreate,
    ConversationDetailResponse,
    ConversationResponse,
    MessageCreateRequest,
    MessageResponse,
)
from app.repositories.conversation_repository import ConversationRepository, MessageRepository
from app.services.chat_service import ChatService

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.post("", response_model=ConversationResponse)
async def create_conversation(
    body: ConversationCreate,
    db: DbSession,
    user: UserORM = Depends(get_current_user),
):
    repo = ConversationRepository(db)
    conv = await repo.create(
        user_id=user.id,
        title=body.title,
        assistant_profile_id=body.assistant_profile_id or user.assistant_profile_id,
        session_id=generate_session_id(),
    )
    return ConversationResponse.model_validate(conv)


@router.get("", response_model=list[ConversationResponse])
async def list_conversations(db: DbSession, user: UserORM = Depends(get_current_user)):
    repo = ConversationRepository(db)
    convs = await repo.list_by_user(user.id)
    return [ConversationResponse.model_validate(c) for c in convs]


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    conversation_id: str,
    db: DbSession,
    user: UserORM = Depends(get_current_user),
):
    repo = ConversationRepository(db)
    conv = await repo.get_with_messages(conversation_id)
    if not conv or conv.user_id != user.id:
        raise HTTPException(status_code=404, detail="Not found")
    return ConversationDetailResponse(
        **ConversationResponse.model_validate(conv).model_dump(),
        messages=[MessageResponse.model_validate(m) for m in conv.messages],
    )


@router.delete("/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    db: DbSession,
    user: UserORM = Depends(get_current_user),
):
    repo = ConversationRepository(db)
    conv = await repo.get_by_id(conversation_id)
    if not conv or conv.user_id != user.id:
        raise HTTPException(status_code=404, detail="Not found")
    conv.is_deleted = True
    return {"ok": True}


@router.get("/{conversation_id}/export")
async def export_conversation(
    conversation_id: str,
    db: DbSession,
    user: UserORM = Depends(get_current_user),
):
    service = ChatService(db)
    data = await service.export_conversation(conversation_id, user.id)
    return PlainTextResponse(data, media_type="application/json")


@router.post("/{conversation_id}/messages", response_model=MessageResponse)
async def post_message_fallback(
    conversation_id: str,
    body: MessageCreateRequest,
    db: DbSession,
    user: UserORM = Depends(get_current_user),
):
    """Non-streaming fallback — collects full response."""
    service = ChatService(db)
    content = ""
    async for event in service.stream_response(conversation_id, user.id, body.content):
        if event.get("type") == "chunk":
            content += event.get("content", "")
        if event.get("type") == "done":
            msg_repo = MessageRepository(db)
            msg = await msg_repo.get_by_id(event["message_id"])
            return MessageResponse.model_validate(msg)
        if event.get("type") == "error":
            raise HTTPException(status_code=500, detail=event.get("message"))
    raise HTTPException(status_code=500, detail="No response")
