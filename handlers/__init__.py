"""Роутеры бота."""
from handlers.diagnostic import router as diagnostic_router
from handlers.admin import router as admin_router

__all__ = ["diagnostic_router", "admin_router"]
