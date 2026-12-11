from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import flet.fastapi as flet_fastapi

from client.main import main as flet_main

from server.api.router import router
from server.core.postgres import async_engine
from server.core.redis import get_redis, pool, pool_binary
from server.exceptions.base import AppException
from server.models.base import Base
from server.settings import settings
from server.services.canvas_service import canvas_service
from server.wbsockets.router import router as ws_router

ASSETS_DIR = Path(__file__).resolve().parents[1] / "client" / "assets"


@asynccontextmanager
async def lifespan(app: FastAPI):
    await get_redis().ping()
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await canvas_service.start()
    yield
    await canvas_service.stop()
    await pool.disconnect()
    await pool_binary.disconnect()
    await async_engine.dispose()


app = FastAPI(
    title="PixelRush",
    description="API for PixelRush",
    version="0.0.3",
    lifespan=lifespan,
)


@app.exception_handler(AppException)
async def app_exception_handler(request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.error, "message": exc.message, "detail": exc.message},
    )


app.include_router(router, prefix="/api")
app.include_router(ws_router)


@app.get("/health")
def health_check():
    return {"status": "healthy"}


settings.uploads_path.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=str(settings.uploads_path)), name="uploads")
app.mount("/", flet_fastapi.app(flet_main, assets_dir=str(ASSETS_DIR)))


if __name__ == "__main__":
    uvicorn.run("server.main:app", host="0.0.0.0", port=settings.API_SERVICE_PORT, reload=settings.DEBUG)
