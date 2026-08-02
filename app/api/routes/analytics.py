from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import require_admin_key
from app.db.session import get_db
from app.models import Appointment, Conversation, Lead, Message, Property
from app.schemas import AnalyticsOut

router = APIRouter(prefix="/analytics", tags=["analytics"], dependencies=[Depends(require_admin_key)])


@router.get("/overview", response_model=AnalyticsOut)
async def analytics_overview(session: Session = Depends(get_db)) -> AnalyticsOut:
    total_conversations = int(session.scalar(select(func.count(Conversation.id))) or 0)
    leads_generated = int(session.scalar(select(func.count(Lead.id))) or 0)
    appointments_booked = int(session.scalar(select(func.count(Appointment.id))) or 0)
    conversion_rate = round((leads_generated / total_conversations * 100), 1) if total_conversations else 0.0

    property_ids = list(
        session.scalars(select(Message.retrieved_property_ids).where(Message.role == "assistant")).all()
    )
    counts: Counter[str] = Counter()
    for ids in property_ids:
        counts.update(ids or [])

    popular: list[dict[str, str | int]] = []
    for property_id, count in counts.most_common(5):
        property_item = session.scalar(select(Property).where(Property.property_id == property_id))
        if property_item:
            popular.append({
                "id": property_item.property_id,
                "title": property_item.title,
                "requests": count,
            })

    return AnalyticsOut(
        total_conversations=total_conversations,
        leads_generated=leads_generated,
        appointments_booked=appointments_booked,
        conversion_rate=conversion_rate,
        popular_properties=popular,
    )
