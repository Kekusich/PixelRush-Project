from fastapi import APIRouter

from pixel_rush_server.api.endpoints import auth, canvas, lobby, match

router = APIRouter()

router.include_router(auth.router, prefix="/auth", tags=["auth"])
router.include_router(canvas.router, prefix="/canvas", tags=["canvas"])
router.include_router(lobby.router, prefix="/lobby", tags=["lobby"])
router.include_router(match.router, prefix="/matches", tags=["matches"])