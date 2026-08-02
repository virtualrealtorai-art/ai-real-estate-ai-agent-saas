import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import require_admin_key
from app.db.session import get_db
from app.models import Conversation, Message

router = APIRouter(prefix="/conversations", tags=["conversations"], dependencies=[Depends(require_admin_key)])


@router.get("")
async def list_conversations(session: Session = Depends(get_db)) -> list[dict[str, object]]:
    statement = select(Conversation).order_by(Conversation.updated_date.desc()).limit(200)
    conversations = list(session.scalars(statement).all())
    output: list[dict[str, object]] = []
    for conversation in conversations:
        last_message = session.scalar(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_date.desc())
            .limit(1)
        )
        output.append({
            "id": str(conversation.id),
            "status": conversation.status,
            "intentScore": conversation.intent_score,
            "visitorId": conversation.visitor_id,
            "lastMessage": last_message.content if last_message else "",
            "updatedAt": conversation.updated_date,
        })
    return output


@router.get("/{conversation_id}")
async def conversation_detail(
    conversation_id: uuid.UUID,
    session: Session = Depends(get_db),
) -> dict[str, object]:
    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_date.asc())
    )
    messages = list(session.scalars(statement).all())
    return {
        "id": str(conversation_id),
        "messages": [
            {
                "id": str(item.id),
                "role": item.role,
                "content": item.content,
                "propertyIds": item.retrieved_property_ids,
                "createdAt": item.created_date,
            }
            for item in messages
        ],
    }
