from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from server.api.deps import get_bearer_token, get_current_session
from server.core.postgres import get_session
from server.services import auth_service
from shared.schemas.auth import (
    AuthResponse,
    LoginRequest,
    RegisterRequest,
    SessionInfoResponse,
)
from shared.schemas.user import UserResponse

router = APIRouter()


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db_session: AsyncSession = Depends(get_session)) -> AuthResponse:
    result = await auth_service.AuthService(db_session).register(payload)
    return AuthResponse(session_token=result.session_token, user=UserResponse.model_validate(result.user))


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest, db_session: AsyncSession = Depends(get_session)) -> AuthResponse:
    result = await auth_service.AuthService(db_session).login(payload.email, payload.password)
    return AuthResponse(session_token=result.session_token, user=UserResponse.model_validate(result.user))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(token: str = Depends(get_bearer_token)) -> None:
    await auth_service.logout(token)


@router.get("/me", response_model=SessionInfoResponse)
async def me(session_payload: dict = Depends(get_current_session)) -> SessionInfoResponse:
    return SessionInfoResponse(**session_payload)