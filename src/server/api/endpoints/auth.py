from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from server.api.deps import get_bearer_token, get_current_session
from server.core.postgres import get_session
from server.services import auth_service, email_codes
from shared.schemas.auth import (
    AuthResponse,
    LoginRequest,
    EmailRequest,
    ConfirmEmailRequest,
    SessionInfoResponse,
)
from shared.schemas.user import UserResponse

router = APIRouter()
# Complete the transaction before the client can use the new credentials.
AuthDB = Annotated[AsyncSession, Depends(get_session, scope="function")]


@router.post("/register", status_code=204)
async def register(payload: EmailRequest, db_session: AuthDB) -> None:
    await auth_service.AuthService(db_session).request_registration(payload.email)


@router.post("/forgot-password", status_code=204)
async def forgot_password(
    payload: EmailRequest, background: BackgroundTasks, db_session: AuthDB
) -> None:
    if await auth_service.AuthService(db_session).request_reset(payload.email):
        background.add_task(email_codes.deliver, payload.email.lower(), "reset")


@router.post("/reset-password", status_code=204)
async def reset_password(payload: ConfirmEmailRequest, db_session: AuthDB) -> None:
    await auth_service.AuthService(db_session).reset_password(payload)


@router.post("/verify-email", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def verify_email(payload: ConfirmEmailRequest, db_session: AuthDB) -> AuthResponse:
    result = await auth_service.AuthService(db_session).register(payload)
    return AuthResponse(session_token=result.session_token, user=UserResponse.model_validate(result.user))


@router.post("/login", response_model=AuthResponse)
async def login(payload: LoginRequest, db_session: AuthDB) -> AuthResponse:
    result = await auth_service.AuthService(db_session).login(payload.email, payload.password)
    return AuthResponse(session_token=result.session_token, user=UserResponse.model_validate(result.user))


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(token: str = Depends(get_bearer_token)) -> None:
    await auth_service.logout(token)


@router.get("/me", response_model=SessionInfoResponse)
async def me(session_payload: dict = Depends(get_current_session)) -> SessionInfoResponse:
    return SessionInfoResponse(**session_payload)