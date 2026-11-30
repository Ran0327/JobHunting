from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.core.errors import (
    ConflictError,
    ForbiddenError,
    RateLimitError,
    ServiceUnavailableError,
    UnauthorizedError,
)
from app.core.security import (
    hash_password,
    verify_dummy_password,
    verify_password,
)
from app.db.uow import UnitOfWork
from app.domain.entities.user import PreferencesEntity, ProfileEntity, UserEntity
from app.integrations.redis import rate_limit
from app.integrations.redis.session_store import (
    create_session,
    delete_session,
    get_session,
)


@dataclass(slots=True)
class AccountBundle:
    user: UserEntity
    profile: ProfileEntity
    preferences: PreferencesEntity


@dataclass(slots=True)
class AuthResult:
    token: str
    account: AccountBundle


class RegistrationServiceD:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def register(
        self, *, email: str, password: str, name: str, client_ip: str
    ) -> AuthResult:
        normalized = email.strip().lower()
        if not await rate_limit.hit(f"rl:register:ip:{client_ip}", 10, 3600):
            raise RateLimitError("注册太频繁，请稍后再试")
        if await self.uow.users.get_by_email(normalized):
            raise ConflictError("这个邮箱已经注册过了")

        user = UserEntity(
            id=uuid4(),
            email=normalized,
            password_hash=hash_password(password),
            status="active",
        )
        await self.uow.users.create(user)

        profile = await self.uow.profiles.create(
            ProfileEntity(
                user_id=user.id,
                name=name,
                contact_email=normalized,
            )
        )
        preferences = await self.uow.preferences.create(
            PreferencesEntity(user_id=user.id)
        )
        await self.uow.commit()

        try:
            token = await create_session(user.id)
        except Exception as exc:
            raise ServiceUnavailableError(
                "账号已创建，但会话创建失败，请直接登录"
            ) from exc

        return AuthResult(
            token=token,
            account=AccountBundle(
                user=user,
                profile=profile,
                preferences=preferences,
            ),
        )


class AuthServiceA:
    def __init__(self, uow: UnitOfWork) -> None:
        self.uow = uow

    async def login(self, *, email: str, password: str, client_ip: str) -> AuthResult:
        normalized = email.strip().lower()
        if not await rate_limit.hit(f"rl:login:ip:{client_ip}", 30, 60):
            raise RateLimitError("登录尝试太频繁，请稍后再试")
        if not await rate_limit.hit(f"rl:login:email:{normalized}", 10, 60):
            raise RateLimitError("登录尝试太频繁，请稍后再试")

        user = await self.uow.users.get_by_email(normalized)
        if not user:
            verify_dummy_password(password)
            raise UnauthorizedError("邮箱或密码不正确")
        if user.status != "active":
            raise ForbiddenError("这个账号已被停用")
        if not verify_password(password, user.password_hash):
            raise UnauthorizedError("邮箱或密码不正确")

        await self.uow.users.update_last_login(user.id, datetime.now(UTC))
        profile, preferences = await self._load_account_parts(user.id)
        await self.uow.commit()

        try:
            token = await create_session(user.id)
        except Exception as exc:
            raise ServiceUnavailableError("会话创建失败，请稍后再试") from exc

        return AuthResult(
            token=token,
            account=AccountBundle(
                user=user,
                profile=profile,
                preferences=preferences,
            ),
        )

    async def logout(self, token: str) -> None:
        await delete_session(token)

    async def get_current_user(self, token: str) -> UserEntity:
        session = await get_session(token)
        if not session:
            raise UnauthorizedError("登录已过期，请重新登录")
        user = await self.uow.users.get_by_id(session.user_id)
        if not user:
            raise UnauthorizedError("登录已过期，请重新登录")
        if user.status != "active":
            raise ForbiddenError("这个账号已被停用")
        return user

    async def me(self, user_id: UUID) -> AccountBundle:
        user = await self.uow.users.get_by_id(user_id)
        if not user:
            raise UnauthorizedError("用户不存在")
        profile, preferences = await self._load_account_parts(user_id)
        return AccountBundle(user=user, profile=profile, preferences=preferences)

    async def _load_account_parts(
        self, user_id: UUID
    ) -> tuple[ProfileEntity, PreferencesEntity]:
        profile = await self.uow.profiles.get_by_user_id(user_id)
        if not profile:
            profile = await self.uow.profiles.create(
                ProfileEntity(user_id=user_id, contact_email="")
            )
        preferences = await self.uow.preferences.get_by_user_id(user_id)
        if not preferences:
            preferences = await self.uow.preferences.create(
                PreferencesEntity(user_id=user_id)
            )
        return profile, preferences
