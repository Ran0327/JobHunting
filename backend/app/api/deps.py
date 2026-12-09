from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import Depends, Request

from app.core.config import get_settings
from app.core.errors import ForbiddenError, UnauthorizedError
from app.db.uow import UnitOfWork
from app.domain.entities.user import UserEntity
from app.services.auth_service import AuthServiceA

settings = get_settings()


async def get_uow() -> AsyncIterator[UnitOfWork]:
    async with UnitOfWork() as uow:
        yield uow


def _extract_token(request: Request) -> str | None:
    authorization = request.headers.get("Authorization", "")
    if authorization.startswith("Bearer "):
        token = authorization[7:].strip()
        if token:
            return token
    return request.cookies.get(settings.session_cookie_name)


def get_session_token(request: Request) -> str:
    token = _extract_token(request)
    if not token:
        raise UnauthorizedError("请先登录")
    return token


async def get_current_user(
    token: str = Depends(get_session_token),
    uow: UnitOfWork = Depends(get_uow),
) -> UserEntity:
    return await AuthServiceA(uow).get_current_user(token)


async def get_optional_current_user(
    request: Request,
    uow: UnitOfWork = Depends(get_uow),
) -> UserEntity | None:
    token = _extract_token(request)
    if not token:
        return None
    try:
        return await AuthServiceA(uow).get_current_user(token)
    except (UnauthorizedError, ForbiddenError):
        return None


async def get_current_user_id(request: Request) -> UUID:
    token = _extract_token(request)
    if not token:
        raise UnauthorizedError("请先登录")
    async with UnitOfWork() as uow:
        user = await AuthServiceA(uow).get_current_user(token)
        return user.id


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"
