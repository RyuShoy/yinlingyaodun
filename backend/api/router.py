"""
API路由汇总
"""

from fastapi import APIRouter

from api.routes import drug, interaction, schedule, chat, metrics, tts

api_router = APIRouter(prefix="/api")
api_router.include_router(drug.router)
api_router.include_router(interaction.router)
api_router.include_router(schedule.router)
api_router.include_router(chat.router)
api_router.include_router(metrics.router)
api_router.include_router(tts.router)
