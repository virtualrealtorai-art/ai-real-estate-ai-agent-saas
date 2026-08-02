import re
import uuid
from datetime import date, datetime

from pydantic import AliasChoices, BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import normalize_user_text


def to_camel(value: str) -> str:
    parts = value.split("_")
    return parts[0] + "".join(part.capitalize() for part in parts[1:])


class APIModel(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True, alias_generator=to_camel)


class PropertyOut(APIModel):
    id: str = Field(validation_alias=AliasChoices("property_id", "id"))
    property_id: str
    title: str
    location: str
    neighborhood: str
    price: int
    bedrooms: int
    bathrooms: float
    property_type: str
    amenities: list[str]
    description: str
    availability: str
    image_url: str
    featured: bool = False
    sqft: int | None = None


class ChatRequest(APIModel):
    message: str = Field(min_length=2, max_length=2000)
    conversation_id: uuid.UUID | None = None
    visitor_id: str | None = Field(default=None, max_length=120)

    @field_validator("message")
    @classmethod
    def clean_message(cls, value: str) -> str:
        return normalize_user_text(value)


class LeadCreate(APIModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=50)
    preferred_location: str = Field(min_length=2, max_length=150)
    budget: str = Field(min_length=2, max_length=100)
    property_requirement: str = Field(min_length=5, max_length=2000)
    conversation_id: uuid.UUID | None = None

    @field_validator("full_name", "phone", "preferred_location", "budget", "property_requirement")
    @classmethod
    def clean_text(cls, value: str) -> str:
        return normalize_user_text(value)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        if not re.fullmatch(r"[+()\-\s0-9]{7,50}", value):
            raise ValueError("Phone number contains unsupported characters.")
        return value


class LeadOut(APIModel):
    id: uuid.UUID
    full_name: str = Field(validation_alias=AliasChoices("name", "full_name"))
    email: EmailStr
    phone: str
    preferred_location: str
    budget: str
    property_requirement: str = Field(validation_alias=AliasChoices("requirements", "property_requirement"))
    status: str
    score: int
    conversation_id: uuid.UUID | None
    created_at: datetime = Field(validation_alias=AliasChoices("created_date", "created_at"))


class AppointmentCreate(APIModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=50)
    appointment_date: date
    appointment_time: str = Field(min_length=3, max_length=40)
    agent: str = Field(default="Alex Rivera", min_length=2, max_length=120)
    property_id: str | None = Field(default=None, max_length=32)
    notes: str = Field(default="", max_length=1000)

    @field_validator("full_name", "phone", "appointment_time", "agent", "notes")
    @classmethod
    def clean_text(cls, value: str) -> str:
        return normalize_user_text(value)

    @field_validator("appointment_date")
    @classmethod
    def future_date(cls, value: date) -> date:
        if value < date.today():
            raise ValueError("Appointment date cannot be in the past.")
        return value


class AppointmentOut(APIModel):
    id: uuid.UUID
    full_name: str = Field(validation_alias=AliasChoices("customer_name", "full_name"))
    email: EmailStr
    phone: str
    appointment_date: date = Field(validation_alias=AliasChoices("date", "appointment_date"))
    appointment_time: str = Field(validation_alias=AliasChoices("time", "appointment_time"))
    agent: str
    property_id: str | None
    notes: str
    status: str
    external_event_id: str | None
    created_at: datetime = Field(validation_alias=AliasChoices("created_date", "created_at"))


class AnalyticsOut(APIModel):
    total_conversations: int
    leads_generated: int
    appointments_booked: int
    conversion_rate: float
    popular_properties: list[dict[str, str | int]]
