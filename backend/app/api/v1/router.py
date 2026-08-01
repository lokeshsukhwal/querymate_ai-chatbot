from fastapi import APIRouter

from app.api.v1.endpoints import attachments, chat, conversations, export, health

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(chat.router)
api_router.include_router(conversations.router)
api_router.include_router(attachments.router)
api_router.include_router(export.router)
