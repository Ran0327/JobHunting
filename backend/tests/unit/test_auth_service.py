from uuid import UUID, uuid4

import pytest

from app.core.errors import ConflictError, UnauthorizedError
from app.core.security import hash_password
from app.domain.entities.user import PreferencesEntity, ProfileEntity, UserEntity
from app.integrations.redis.session_store import SessionData
from app.services import auth_service


class FakeUserRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, UserEntity] = {}

    async def get_by_email(self, email: str) -> UserEntity | None:
        return next((user for user in self.items.values() if user.email == email), None)

    async def get_by_id(self, user_id: UUID) -> UserEntity | None:
        return self.items.get(user_id)

    async def create(self, user: UserEntity) -> UserEntity:
        self.items[user.id] = user
        return user

    async def update_last_login(self, user_id: UUID, at) -> None:
        user = self.items.get(user_id)
        if user:
            user.last_login_at = at


class FakeProfileRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, ProfileEntity] = {}

    async def get_by_user_id(self, user_id: UUID) -> ProfileEntity | None:
        return self.items.get(user_id)

    async def create(self, profile: ProfileEntity) -> ProfileEntity:
        profile.directions = []
        self.items[profile.user_id] = profile
        return profile

    async def update(self, user_id: UUID, values: dict[str, object]) -> ProfileEntity | None:
        profile = self.items.get(user_id)
        if not profile:
            return None
        for field, value in values.items():
            setattr(profile, field, value)
        return profile

    async def replace_directions(self, user_id: UUID, directions: list[str]) -> None:
        profile = self.items.get(user_id)
        if profile:
            profile.directions = directions


class FakePreferenceRepository:
    def __init__(self) -> None:
        self.items: dict[UUID, PreferencesEntity] = {}

    async def get_by_user_id(self, user_id: UUID) -> PreferencesEntity | None:
        return self.items.get(user_id)

    async def create(self, preferences: PreferencesEntity) -> PreferencesEntity:
        self.items[preferences.user_id] = preferences
        return preferences


class FakeUnitOfWork:
    def __init__(self) -> None:
        self.users = FakeUserRepository()
        self.profiles = FakeProfileRepository()
        self.preferences = FakePreferenceRepository()
        self.commits = 0
        self.rollbacks = 0

    async def commit(self) -> None:
        self.commits += 1

    async def rollback(self) -> None:
        self.rollbacks += 1


@pytest.fixture
def uow() -> FakeUnitOfWork:
    return FakeUnitOfWork()


@pytest.fixture(autouse=True)
def patch_infrastructure(monkeypatch: pytest.MonkeyPatch) -> None:
    async def fake_hit(*args, **kwargs) -> bool:
        return True

    async def fake_create_session(user_id: UUID) -> str:
        return f"token-{user_id}"

    monkeypatch.setattr(auth_service.rate_limit, "hit", fake_hit)
    monkeypatch.setattr(auth_service, "create_session", fake_create_session)


@pytest.mark.asyncio
async def test_register_creates_user_profile_and_preferences(
    uow: FakeUnitOfWork,
) -> None:
    result = await auth_service.RegistrationServiceD(uow).register(
        email="Lin@Example.com",
        password="password123",
        name="林晚宁",
        client_ip="127.0.0.1",
    )

    assert result.token.startswith("token-")
    assert uow.commits == 1
    assert len(uow.users.items) == 1
    user = next(iter(uow.users.items.values()))
    assert user.email == "lin@example.com"
    assert uow.profiles.items[user.id].name == "林晚宁"
    assert user.id in uow.preferences.items


@pytest.mark.asyncio
async def test_register_rejects_duplicate_email(uow: FakeUnitOfWork) -> None:
    service = auth_service.RegistrationServiceD(uow)
    await service.register(
        email="lin@example.com",
        password="password123",
        name="林晚宁",
        client_ip="127.0.0.1",
    )

    with pytest.raises(ConflictError):
        await service.register(
            email="lin@example.com",
            password="password123",
            name="另一个人",
            client_ip="127.0.0.1",
        )


@pytest.mark.asyncio
async def test_login_returns_account_and_updates_last_login(
    uow: FakeUnitOfWork,
) -> None:
    user = UserEntity(
        id=uuid4(),
        email="lin@example.com",
        password_hash=hash_password("password123"),
        status="active",
    )
    uow.users.items[user.id] = user
    await uow.profiles.create(ProfileEntity(user_id=user.id, name="林晚宁"))
    await uow.preferences.create(PreferencesEntity(user_id=user.id))

    result = await auth_service.AuthServiceA(uow).login(
        email="LIN@example.com",
        password="password123",
        client_ip="127.0.0.1",
    )

    assert result.token.startswith("token-")
    assert result.account.profile.name == "林晚宁"
    assert uow.commits == 1
    assert user.last_login_at is not None


@pytest.mark.asyncio
async def test_login_rejects_wrong_password(uow: FakeUnitOfWork) -> None:
    user = UserEntity(
        id=uuid4(),
        email="lin@example.com",
        password_hash=hash_password("password123"),
        status="active",
    )
    uow.users.items[user.id] = user

    with pytest.raises(UnauthorizedError):
        await auth_service.AuthServiceA(uow).login(
            email="lin@example.com",
            password="wrong",
            client_ip="127.0.0.1",
        )


@pytest.mark.asyncio
async def test_get_current_user_uses_redis_session(
    uow: FakeUnitOfWork, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = UserEntity(
        id=uuid4(),
        email="lin@example.com",
        password_hash="hash",
        status="active",
    )
    uow.users.items[user.id] = user

    async def fake_get_session(token: str) -> SessionData:
        return SessionData(user_id=user.id, created_at=0, last_seen_at=0)

    monkeypatch.setattr(auth_service, "get_session", fake_get_session)

    current = await auth_service.AuthServiceA(uow).get_current_user("token")

    assert current.id == user.id
