from fastapi import APIRouter
from app.api.routes import admin, analytics, appointments, chat, conversations, leads, properties

api_router = APIRouter()
api_router.include_router(properties.router)
api_router.include_router(chat.router)
api_router.include_router(leads.router)
api_router.include_router(appointments.router)
api_router.include_router(conversations.router)
api_router.include_router(analytics.router)
api_router.include_router(admin.router)
