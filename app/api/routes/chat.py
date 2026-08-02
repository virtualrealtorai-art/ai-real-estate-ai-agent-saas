import json
import re

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.limiter import limiter
from app.db.session import SessionLocal, get_db
from app.models import Conversation, Message
from app.schemas import ChatRequest, PropertyOut
from app.services.ai import real_estate_ai
from app.services.rag import property_retriever

router = APIRouter(prefix="/chat", tags=["chat"])


def estimate_intent(message: str) -> int:
    lower = message.lower()
    score = 25
    score += 12 if re.search(r"\$|budget|under|million|\bk\b", lower) else 0
    score += 10 if re.search(r"\d+\s*(?:bed|bedroom)", lower) else 0
    score += 10 if any(item in lower for item in [
        "brickell", "miami beach", "coconut grove", "coral gables", "key biscayne",
        "edgewater", "wynwood", "sunny isles",
    ]) else 0
    score += 15 if any(item in lower for item in ["buy", "purchase", "moving", "relocating", "investment"]) else 0
    score += 18 if any(item in lower for item in ["viewing", "appointment", "call", "this week", "soon"]) else 0
    return min(score, 99)


def sse(event: str, payload: dict[str, object]) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, default=str)}\n\n"


@router.post("/stream")
@limiter.limit(settings.chat_rate_limit)
async def stream_chat(
    request: Request,
    payload: ChatRequest,
    session: Session = Depends(get_db),
) -> StreamingResponse:
    conversation = session.get(Conversation, payload.conversation_id) if payload.conversation_id else None
    history_messages: list[Message] = []
    if conversation:
        recent = list(session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_date.desc())
            .limit(8)
        ).all())
        history_messages = list(reversed(recent))

    if not conversation:
        conversation = Conversation(visitor_id=payload.visitor_id, intent_score=estimate_intent(payload.message))
        session.add(conversation)
        session.flush()
    else:
        conversation.intent_score = max(conversation.intent_score, estimate_intent(payload.message))

    session.add(Message(
        conversation_id=conversation.id,
        role="user",
        content=payload.message,
        retrieved_property_ids=[],
    ))
    session.commit()

    matches = await property_retriever.search(session, payload.message)
    context = property_retriever.context(matches)
    history = "\n".join(f"{item.role.upper()}: {item.content}" for item in history_messages)
    serialized_properties = [
        PropertyOut.model_validate(item).model_dump(mode="json", by_alias=True)
        for item in matches
    ]
    conversation_id = conversation.id

    async def event_stream():
        yield sse("meta", {"conversation_id": str(conversation_id), "properties": serialized_properties})
        answer = ""
        try:
            async for token in real_estate_ai.stream(payload.message, context, matches, history):
                answer += token
                yield sse("token", {"token": token})
        except Exception:
            yield sse("error", {"message": "The AI service could not complete this response."})
            return

        with SessionLocal() as write_session:
            write_session.add(Message(
                conversation_id=conversation_id,
                role="assistant",
                content=answer.strip(),
                retrieved_property_ids=[item.property_id for item in matches],
            ))
            conversation_record = write_session.get(Conversation, conversation_id)
            if conversation_record:
                conversation_record.status = "qualified" if conversation_record.intent_score >= 70 else "active"
            write_session.commit()
        yield sse("done", {"ok": True})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
