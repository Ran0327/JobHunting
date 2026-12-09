from fastapi import APIRouter, Depends, Request, Response, status

from app.api.cookies import clear_session_cookie, set_session_cookie
from app.api.deps import get_client_ip, get_current_user, get_uow
from app.core.config import get_settings
from app.db.uow import UnitOfWork
from app.domain.entities.user import UserEntity
from app.schemas.auth import LoginRequest, MeOut, RegisterRequest
from app.services.auth_service import AuthServiceA, RegistrationServiceD

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()


@router.post("/register", response_model=MeOut, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    uow: UnitOfWork = Depends(get_uow),
) -> MeOut:
    result = await RegistrationServiceD(uow).register(
        email=str(payload.email),
        password=payload.password,
        name=payload.name,
        client_ip=get_client_ip(request),
    )
    set_session_cookie(response, result.token)
    return MeOut.from_entities(
        result.account.user,
        result.account.profile,
        result.account.preferences,
        result.token,
    )


@router.post("/login", response_model=MeOut)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    uow: UnitOfWork = Depends(get_uow),
) -> MeOut:
    result = await AuthServiceA(uow).login(
        email=str(payload.email),
        password=payload.password,
        client_ip=get_client_ip(request),
    )
    set_session_cookie(response, result.token)
    return MeOut.from_entities(
        result.account.user,
        result.account.profile,
        result.account.preferences,
        result.token,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    uow: UnitOfWork = Depends(get_uow),
) -> None:
    token = request.cookies.get(settings.session_cookie_name)
    if token:
        await AuthServiceA(uow).logout(token)
    clear_session_cookie(response)


@router.get("/me", response_model=MeOut)
async def me(
    current_user: UserEntity = Depends(get_current_user),
    uow: UnitOfWork = Depends(get_uow),
) -> MeOut:
    account = await AuthServiceA(uow).me(current_user.id)
    return MeOut.from_entities(account.user, account.profile, account.preferences)
