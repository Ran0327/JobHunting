from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LegacyProfileIn(BaseModel):
    name: str = ""
    school: str = ""
    major: str = ""
    cohort: str = ""
    city: str = ""
    phone: str = ""
    email: str = ""
    status: str = ""
    background: str = ""
    directions: list[str] = Field(default_factory=list)
    salaryExpect: str = ""
    avatarFileId: UUID | None = None


class LegacySectionIn(BaseModel):
    title: str = ""
    before: str = ""
    after: str = ""


class LegacyTaskIn(BaseModel):
    id: str
    title: str = ""
    done: bool = False
    detail: str = ""


class LegacyDraftIn(BaseModel):
    id: str
    label: str = "版本一"
    savedAt: str = ""
    summary: str = ""
    sections: list[LegacySectionIn] = Field(default_factory=list)
    body: str | None = None
    documentFileId: UUID | None = None


class LegacyResumeIn(BaseModel):
    id: str
    name: str
    target: str = ""
    blurb: str = ""
    summary: str = ""
    sections: list[LegacySectionIn] = Field(default_factory=list)
    tasks: list[LegacyTaskIn] = Field(default_factory=list)
    drafts: list[LegacyDraftIn] = Field(default_factory=list)


class LegacyReviewIn(BaseModel):
    questions: str = ""
    answers: str = ""
    problems: str = ""
    gaps: str = ""
    feedback: str = ""
    prepare: str = ""


class LegacyRoundIn(BaseModel):
    id: str
    order: int = 0
    name: str = ""
    date: str = ""
    time: str = ""
    mode: str = ""
    interviewer: str = ""
    place: str = ""
    note: str = ""
    status: str = ""
    result: str = ""
    review: LegacyReviewIn = Field(default_factory=LegacyReviewIn)


class LegacyApplicationIn(BaseModel):
    id: str
    jobId: str
    stage: str
    viewed: bool = False
    note: str = ""
    next: str = ""
    when: str = ""
    interviewAt: str = ""
    interviewTime: str = ""
    resumeId: str | None = None
    draftId: str | None = None
    nameStyleId: str | None = None
    rounds: list[LegacyRoundIn] = Field(default_factory=list)


class LegacyShareIn(BaseModel):
    id: str
    title: str
    excerpt: str = ""
    at: str = ""
    draftId: str | None = None
    resumeId: str | None = None


class LegacyPostIn(BaseModel):
    id: str
    title: str
    category: str = "其他"
    body: str = ""
    at: str = ""
    updatedAt: str = ""


class LegacyCommentIn(BaseModel):
    id: str
    postId: str
    text: str
    at: str = ""


class LegacyChatMessageIn(BaseModel):
    id: str
    role: str
    text: str
    image: str | None = None


class LegacyChatIn(BaseModel):
    id: str
    title: str = "新对话"
    messages: list[LegacyChatMessageIn] = Field(default_factory=list)


class LegacyStateIn(BaseModel):
    model_config = ConfigDict(extra="ignore")

    schemaVersion: int | None = None
    profile: LegacyProfileIn = Field(default_factory=LegacyProfileIn)
    favorites: list[str] = Field(default_factory=list)
    applications: list[LegacyApplicationIn] = Field(default_factory=list)
    resumes: list[LegacyResumeIn] = Field(default_factory=list)
    currentResumeId: str | None = None
    currentDraftId: str | None = None
    currentDraftByResume: dict[str, str] = Field(default_factory=dict)
    nameStyleId: str = "name-role"
    lastChecklistAt: int = 0
    shares: list[LegacyShareIn] = Field(default_factory=list)
    shareLikes: list[str] = Field(default_factory=list)
    shareSaves: list[str] = Field(default_factory=list)
    shareComments: list[LegacyCommentIn] = Field(default_factory=list)
    posts: list[LegacyPostIn] = Field(default_factory=list)
    postLikes: list[str] = Field(default_factory=list)
    postSaves: list[str] = Field(default_factory=list)
    postComments: list[LegacyCommentIn] = Field(default_factory=list)
    chats: list[LegacyChatIn] = Field(default_factory=list)
    clientRequestId: str = Field(min_length=1, max_length=64)


class LegacyImportResult(BaseModel):
    imported: bool = True
    resumes: int = 0
    drafts: int = 0
    applications: int = 0
    shares: int = 0
    posts: int = 0
    comments: int = 0
    chats: int = 0
    resumeIdMap: dict[str, UUID] = Field(default_factory=dict)
    draftIdMap: dict[str, UUID] = Field(default_factory=dict)
    applicationIdMap: dict[str, UUID] = Field(default_factory=dict)
    itemIdMap: dict[str, UUID] = Field(default_factory=dict)
    chatIdMap: dict[str, UUID] = Field(default_factory=dict)
