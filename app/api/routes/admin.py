from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import require_admin_key
from app.db.session import get_db
from app.models import Property
from app.services.vector_index import faiss_property_index

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin_key)])


@router.post("/reindex-properties")
async def reindex_properties(session: Session = Depends(get_db)) -> dict[str, int | bool]:
    properties = list(session.scalars(select(Property).order_by(Property.property_id)).all())
    indexed = await faiss_property_index.ensure_index(properties, force=True)
    return {"ok": True, "indexed": indexed}
