from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
import flet.fastapi as flet_fastapi

from client.main import main as flet_main

from server.api.router import router
from server.core.postgres import async_engine
from server.core.redis import pool, get_redis
from server.exceptions.base import AppException
from server.models import Base
from server.settings import settings
from server.wbsockets.router import router as ws_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await get_redis().ping()
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await pool.disconnect()
    await async_engine.dispose()


app = FastAPI(
    title="PixelRush",
    description="API for PixelRush",
    version="0.0.3",
    lifespan=lifespan,
)


@app.exception_handler(AppException)
async def app_exception_handler(request, exc: AppException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


app.include_router(router, prefix="/api")
app.include_router(ws_router)

settings.MEDIA_DIR.mkdir(parents=True, exist_ok=True)
media_files = CORSMiddleware(
    app=StaticFiles(directory=settings.MEDIA_DIR),
    allow_origins=["*"],
    allow_methods=["GET", "HEAD"],
    allow_headers=["*"],
)
app.mount("/media", media_files, name="media")


@app.get("/health")
def health_check():
    return {"status": "healthy"}


app.mount("/", flet_fastapi.app(flet_main))


if __name__ == "__main__":
    uvicorn.run("server.main:app", host="0.0.0.0", port=settings.API_SERVICE_PORT, reload=settings.DEBUG)
