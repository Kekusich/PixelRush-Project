from fastapi import APIRouter

router = APIRouter()

@router.get("/ping")
async def ping() -> dict:
    """Проверка проводки роутера."""
    return {"ping": "pong"}