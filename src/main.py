import uvicorn
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import JSONResponse, RedirectResponse

from settings import settings
from core.postgres import async_engine
from core.redis import pool, get_redis
from pixel_rush_server.api.router import router
from pixel_rush_server.websockets.router import router as ws_router
from exceptions.base import AppException


@asynccontextmanager
async def lifespan(app: FastAPI):
    await get_redis().ping()
    yield
    await pool.disconnect()
    await async_engine.dispose()


app = FastAPI(
    title="PixelRush",
    description="API for PixelRush",
    version="0.0.1",
    lifespan=lifespan,
)


@app.exception_handler(AppException)
async def app_exception_handler(request, exc: AppException):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


app.include_router(router, prefix="/api")
app.include_router(ws_router)


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=settings.API_SERVICE_PORT, reload=True)