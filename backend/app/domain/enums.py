from enum import StrEnum


class UserStatus(StrEnum):
    ACTIVE = "active"
    DISABLED = "disabled"


class FilePurpose(StrEnum):
    AVATAR = "avatar"
    RESUME_DOCX = "resume_docx"
    RESUME_IMPORT = "resume_import"
    AI_IMAGE = "ai_image"
    AI_DOCUMENT = "ai_document"


class FileVisibility(StrEnum):
    PRIVATE = "private"
    PUBLIC = "public"


class FileStatus(StrEnum):
    PENDING = "pending"
    READY = "ready"
    DELETED = "deleted"


class Employment(StrEnum):
    DIRECT = "direct"
    OUTSOURCED = "outsourced"
    AGENCY = "agency"
    INTERNSHIP = "internship"
    TRAINING = "training"


class RecruitType(StrEnum):
    CAMPUS = "campus"
    SOCIAL = "social"
    INTERNSHIP = "internship"


class RiskLevel(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ResumeStatus(StrEnum):
    ACTIVE = "active"
    ARCHIVED = "archived"


class DraftSource(StrEnum):
    EDITOR = "editor"
    IMPORT = "import"
    GENERATED = "generated"


class ApplicationStage(StrEnum):
    APPLIED = "applied"
    WRITTEN_TEST = "written_test"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"


class InterviewMode(StrEnum):
    ONLINE = "online"
    OFFLINE = "offline"


class RoundStatus(StrEnum):
    PENDING = "pending"
    SCHEDULED = "scheduled"
    DONE = "done"


class RoundResult(StrEnum):
    PENDING = "pending"
    PASSED = "passed"
    FAILED = "failed"


class CommunityKind(StrEnum):
    RESUME_SHARE = "resume_share"
    POST = "post"


class CommunityCategory(StrEnum):
    EXPERIENCE = "experience"
    INTERVIEW = "interview"
    QA = "qa"
    OTHER = "other"


class CommunityStatus(StrEnum):
    PUBLISHED = "published"
    HIDDEN = "hidden"
    DELETED = "deleted"


class AiRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class AiMessageStatus(StrEnum):
    STREAMING = "streaming"
    COMPLETE = "complete"
    FAILED = "failed"
    ABORTED = "aborted"


class AttachmentKind(StrEnum):
    IMAGE = "image"
    DOCUMENT = "document"
