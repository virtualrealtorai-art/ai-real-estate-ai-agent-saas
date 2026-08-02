from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.limiter import limiter
from app.core.security import require_admin_key
from app.db.session import get_db
from app.models import Appointment, Property
from app.schemas import AppointmentCreate, AppointmentOut

router = APIRouter(prefix="/appointments", tags=["appointments"])


@router.post("", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
@limiter.limit(settings.write_rate_limit)
async def create_appointment(
    request: Request,
    payload: AppointmentCreate,
    session: Session = Depends(get_db),
) -> Appointment:
    if payload.property_id:
        exists = session.scalar(select(Property.property_id).where(Property.property_id == payload.property_id))
        if not exists:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected property was not found.")

    appointment = Appointment(
        customer_name=payload.full_name,
        email=str(payload.email),
        phone=payload.phone,
        date=payload.appointment_date,
        time=payload.appointment_time,
        agent=payload.agent,
        property_id=payload.property_id,
        notes=payload.notes,
        status="confirmed",
    )
    session.add(appointment)
    session.commit()
    session.refresh(appointment)
    return appointment


@router.get("", response_model=list[AppointmentOut], dependencies=[Depends(require_admin_key)])
async def list_appointments(session: Session = Depends(get_db)) -> list[Appointment]:
    statement = select(Appointment).order_by(Appointment.date.asc(), Appointment.time.asc()).limit(500)
    return list(session.scalars(statement).all())
