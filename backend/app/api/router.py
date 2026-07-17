from fastapi import APIRouter

from app.api.debug import router as debug_router
from app.api.interaction import router as interaction_router
from app.api.chat import router as chat_router
from app.api.followups import router as followups_router

router = APIRouter()
router.include_router(interaction_router)
router.include_router(debug_router)
router.include_router(chat_router)
router.include_router(followups_router)







