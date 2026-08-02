from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models import Property
from app.schemas import PropertyOut

router = APIRouter(prefix="/properties", tags=["properties"])


@router.get("", response_model=list[PropertyOut])
async def list_properties(
    location: str | None = Query(default=None, max_length=120),
    max_price: int | None = Query(default=None, ge=0),
    bedrooms: int | None = Query(default=None, ge=0, le=20),
    property_type: str | None = Query(default=None, max_length=80),
    session: Session = Depends(get_db),
) -> list[Property]:
    statement = select(Property).where(
        Property.availability.in_(["Available", "Viewing this week", "Private appointment"])
    )
    if location:
        statement = statement.where(Property.location.ilike(f"%{location}%"))
    if max_price:
        statement = statement.where(Property.price <= max_price)
    if bedrooms:
        statement = statement.where(Property.bedrooms >= bedrooms)
    if property_type:
        statement = statement.where(Property.property_type.ilike(f"%{property_type}%"))
    statement = statement.order_by(Property.featured.desc(), Property.price.asc())
    return list(session.scalars(statement).all())


@router.get("/{property_id}", response_model=PropertyOut)
async def get_property(property_id: str, session: Session = Depends(get_db)) -> Property:
    property_item = session.scalar(select(Property).where(Property.property_id == property_id))
    if not property_item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Property not found.")
    return property_item
