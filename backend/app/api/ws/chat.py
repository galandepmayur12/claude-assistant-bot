"""WebSocket chat handler — streaming Claude responses."""

import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.database import AsyncSessionLocal
from app.services.chat_service import ChatService

router = APIRouter()


@router.websocket("/ws/chat/{conversation_id}")
async def websocket_chat(websocket: WebSocket, conversation_id: str):
    await websocket.accept()
    user_id = websocket.query_params.get("user_id")
    if not user_id:
        await websocket.send_json({"type": "error", "message": "user_id required"})
        await websocket.close()
        return

    session_id = websocket.query_params.get("session_id")

    try:
        while True:
            raw = await websocket.receive_text()
            data = json.loads(raw)
            msg_type = data.get("type")

            async with AsyncSessionLocal() as db:
                service = ChatService(db)

                if msg_type == "stop":
                    sid = data.get("session_id") or session_id
                    if sid:
                        await service.stop(sid)
                    await websocket.send_json({"type": "stopped"})
                    continue

                if msg_type == "regenerate":
                    async for event in service.regenerate(conversation_id, user_id):
                        await websocket.send_json(event)
                    await db.commit()
                    continue

                if msg_type == "message":
                    content = data.get("content", "").strip()
                    if not content:
                        continue
                    async for event in service.stream_response(
                        conversation_id,
                        user_id,
                        content,
                        session_id=data.get("session_id") or session_id,
                    ):
                        await websocket.send_json(event)
                    await db.commit()
                    continue

                await websocket.send_json({"type": "error", "message": f"Unknown type: {msg_type}"})

    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
