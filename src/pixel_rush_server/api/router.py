from fastapi import APIRouter

from pixel_rush_server.api.endpoints.auth import router as auth_router
from pixel_rush_server.api.endpoints.canvas import router as canvas_router
from pixel_rush_server.api.endpoints.lobby import router as lobby_router
from pixel_rush_server.api.endpoints.match import router as match_router

router = APIRouter()

router.include_router(auth.router, prefix="/auth", tags=["auth"])
router.include_router(canvas.router, prefix="/canvas", tags=["canvas"])
router.include_router(lobby.router, prefix="/lobby", tags=["lobby"])
router.include_router(match.router, prefix="/matches", tags=["matches"])