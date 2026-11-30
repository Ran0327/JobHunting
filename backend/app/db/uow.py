from types import TracebackType

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import session_factory
from app.repositories.ai import AiMessageRepository, AiThreadRepository
from app.repositories.applications import (
    ApplicationRepository,
    InterviewRoundRepository,
)
from app.repositories.community import CommunityRepository
from app.repositories.favorites import FavoriteRepository
from app.repositories.files import FileRepository
from app.repositories.jobs import JobRepository
from app.repositories.legacy import LegacyImportRepository
from app.repositories.preferences import PreferenceRepository
from app.repositories.profiles import ProfileRepository
from app.repositories.resumes import DraftRepository, ResumeRepository
from app.repositories.users import UserRepository


class UnitOfWork:
    def __init__(self) -> None:
        self.session: AsyncSession | None = None
        self.users: UserRepository
        self.profiles: ProfileRepository
        self.preferences: PreferenceRepository
        self.files: FileRepository
        self.resumes: ResumeRepository
        self.drafts: DraftRepository
        self.applications: ApplicationRepository
        self.rounds: InterviewRoundRepository
        self.community: CommunityRepository
        self.ai_threads: AiThreadRepository
        self.ai_messages: AiMessageRepository
        self.legacy_imports: LegacyImportRepository
        self.jobs: JobRepository
        self.favorites: FavoriteRepository

    async def __aenter__(self) -> "UnitOfWork":
        self.session = session_factory()
        self.users = UserRepository(self.session)
        self.profiles = ProfileRepository(self.session)
        self.preferences = PreferenceRepository(self.session)
        self.files = FileRepository(self.session)
        self.resumes = ResumeRepository(self.session)
        self.drafts = DraftRepository(self.session)
        self.applications = ApplicationRepository(self.session)
        self.rounds = InterviewRoundRepository(self.session)
        self.community = CommunityRepository(self.session)
        self.ai_threads = AiThreadRepository(self.session)
        self.ai_messages = AiMessageRepository(self.session)
        self.legacy_imports = LegacyImportRepository(self.session)
        self.jobs = JobRepository(self.session)
        self.favorites = FavoriteRepository(self.session)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self.session is None:
            return
        if exc_type is not None:
            await self.session.rollback()
        await self.session.close()

    async def commit(self) -> None:
        if self.session is None:
            raise RuntimeError("UnitOfWork is not active")
        await self.session.commit()

    async def rollback(self) -> None:
        if self.session is None:
            raise RuntimeError("UnitOfWork is not active")
        await self.session.rollback()
