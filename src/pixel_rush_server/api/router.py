from fastapi import APIRouter

from pixel_rush_server.api.endpoints.auth import router as auth_router
from pixel_rush_server.api.endpoints.canvas import router as canvas_router
from pixel_rush_server.api.endpoints.lobby import router as lobby_router
from pixel_rush_server.api.endpoints.match import router as match_router

router = APIRouter()

router.include_router(auth_router, prefix="/auth", tags=["auth"])
router.include_router(canvas_router, prefix="/canvas", tags=["canvas"])
router.include_router(lobby_router, prefix="/lobby", tags=["lobby"])
router.include_router(match_router, prefix="/matches", tags=["matches"])