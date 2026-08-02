from sqlalchemy import func, select

from app.db.seed import DEMO_CONVERSATIONS, DEMO_LEADS, PROPERTIES, demo_appointments
from app.db.session import Base, SessionLocal, engine
from app.models import Appointment, Conversation, Lead, Message, Property
from app.services.vector_index import faiss_property_index


async def initialize_database(force_reindex: bool = False) -> dict[str, int]:
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as session:
        property_count = int(session.scalar(select(func.count(Property.id))) or 0)
        if property_count == 0:
            session.add_all([Property(**item) for item in PROPERTIES])

        conversation_count = int(session.scalar(select(func.count(Conversation.id))) or 0)
        if conversation_count == 0:
            for item in DEMO_CONVERSATIONS:
                conversation = Conversation(
                    visitor_id=item["visitor_id"],
                    status=item["status"],
                    intent_score=item["intent_score"],
                )
                session.add(conversation)
                session.flush()
                session.add_all([
                    Message(
                        conversation_id=conversation.id,
                        role="user",
                        content=item["user_message"],
                        retrieved_property_ids=[],
                    ),
                    Message(
                        conversation_id=conversation.id,
                        role="assistant",
                        content=item["assistant_message"],
                        retrieved_property_ids=item["property_ids"],
                    ),
                ])

        lead_count = int(session.scalar(select(func.count(Lead.id))) or 0)
        if lead_count == 0:
            session.add_all([Lead(**item) for item in DEMO_LEADS])

        appointment_count = int(session.scalar(select(func.count(Appointment.id))) or 0)
        if appointment_count == 0:
            session.add_all([Appointment(**item) for item in demo_appointments()])

        session.commit()

        properties = list(session.scalars(select(Property).order_by(Property.property_id)).all())
        leads = int(session.scalar(select(func.count(Lead.id))) or 0)
        appointments = int(session.scalar(select(func.count(Appointment.id))) or 0)
        conversations = int(session.scalar(select(func.count(Conversation.id))) or 0)

    indexed = await faiss_property_index.ensure_index(properties, force=force_reindex)
    return {
        "properties": len(properties),
        "indexed": indexed,
        "leads": leads,
        "appointments": appointments,
        "conversations": conversations,
    }
