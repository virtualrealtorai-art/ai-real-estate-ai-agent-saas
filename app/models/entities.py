import uuid
from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Float, ForeignKey, Integer, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Property(Base):
    __tablename__ = "properties"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    property_id: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(180), index=True)
    location: Mapped[str] = mapped_column(String(180), index=True)
    neighborhood: Mapped[str] = mapped_column(String(100), index=True)
    price: Mapped[int] = mapped_column(Integer, index=True)
    bedrooms: Mapped[int] = mapped_column(Integer, index=True)
    bathrooms: Mapped[float] = mapped_column(Float)
    property_type: Mapped[str] = mapped_column(String(80), index=True)
    amenities: Mapped[list[str]] = mapped_column(JSON, default=list)
    description: Mapped[str] = mapped_column(Text)
    availability: Mapped[str] = mapped_column(String(80), index=True)
    image_url: Mapped[str] = mapped_column(Text)
    featured: Mapped[bool] = mapped_column(default=False)
    sqft: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_date: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_date: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), index=True)
    email: Mapped[str] = mapped_column(String(255), index=True)
    phone: Mapped[str] = mapped_column(String(50))
    budget: Mapped[str] = mapped_column(String(100))
    preferred_location: Mapped[str] = mapped_column(String(150), index=True)
    requirements: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(40), default="New", index=True)
    score: Mapped[int] = mapped_column(Integer, default=70)
    conversation_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("conversations.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_date: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    visitor_id: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    status: Mapped[str] = mapped_column(String(40), default="active", index=True)
    intent_score: Mapped[int] = mapped_column(Integer, default=25)
    created_date: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    updated_date: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())
    messages: Mapped[list["Message"]] = relationship(back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        index=True,
    )
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    retrieved_property_ids: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_date: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
    conversation: Mapped[Conversation] = relationship(back_populates="messages")


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_name: Mapped[str] = mapped_column(String(120))
    date: Mapped[date] = mapped_column(Date, index=True)
    time: Mapped[str] = mapped_column(String(40))
    agent: Mapped[str] = mapped_column(String(120), default="Alex Rivera")
    status: Mapped[str] = mapped_column(String(40), default="confirmed", index=True)

    email: Mapped[str] = mapped_column(String(255), index=True)
    phone: Mapped[str] = mapped_column(String(50))
    property_id: Mapped[str | None] = mapped_column(
        String(32),
        ForeignKey("properties.property_id", ondelete="SET NULL"),
        nullable=True,
    )
    notes: Mapped[str] = mapped_column(Text, default="")
    external_event_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_date: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)
