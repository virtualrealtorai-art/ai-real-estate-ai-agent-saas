import re

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.limiter import limiter
from app.core.security import require_admin_key
from app.db.session import get_db
from app.models import Lead
from app.schemas import LeadCreate, LeadOut

router = APIRouter(prefix="/leads", tags=["leads"])


def score_lead(payload: LeadCreate) -> int:
    text = f"{payload.budget} {payload.property_requirement}".lower()
    score = 48
    score += 12 if re.search(r"\$|million|\bk\b|budget", text) else 0
    score += 10 if re.search(r"\d+\s*(?:bed|bedroom)", text) else 0
    score += 10 if payload.preferred_location.strip() else 0
    score += 12 if any(item in text for item in ["soon", "month", "week", "relocat", "moving", "viewing"]) else 0
    return min(score, 98)


@router.post("", response_model=LeadOut, status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.write_rate_limit)
async def create_lead(
    request: Request,
    payload: LeadCreate,
    session: Session = Depends(get_db),
) -> Lead:
    lead = Lead(
        name=payload.full_name,
        email=str(payload.email),
        phone=payload.phone,
        budget=payload.budget,
        preferred_location=payload.preferred_location,
        requirements=payload.property_requirement,
        conversation_id=payload.conversation_id,
        score=score_lead(payload),
    )
    session.add(lead)
    session.commit()
    session.refresh(lead)
    return lead


@router.get("", response_model=list[LeadOut], dependencies=[Depends(require_admin_key)])
async def list_leads(session: Session = Depends(get_db)) -> list[Lead]:
    statement = select(Lead).order_by(Lead.created_date.desc()).limit(500)
    return list(session.scalars(statement).all())
