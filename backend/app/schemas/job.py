import datetime as dt

from pydantic import BaseModel, Field

from app.domain.entities.job import JobEntity, JobPartEntity


class JobPartOut(BaseModel):
    label: str
    value: str

    @classmethod
    def from_entity(cls, entity: JobPartEntity) -> "JobPartOut":
        return cls(label=entity.label, value=entity.value)


class JobOut(BaseModel):
    id: str
    title: str
    aliases: list[str]
    company: str
    size: str
    commute: str
    family: str
    salary: str
    parts: list[JobPartOut]
    conditions: list[str]
    negotiate: list[str]
    employment: str
    recruit: str
    tags: list[str]
    reasons: list[str]
    gaps: list[str]
    duties: list[str]
    rest: str
    atmosphere: str
    insider: str
    channel: str
    channelOk: bool
    risk: str
    riskText: str
    extra: str
    recommend: bool
    source: str = "manual"
    externalId: str = ""
    sourceUrl: str = ""
    jd: str = ""
    firstSeenAt: dt.datetime | None = None
    lastSeenAt: dt.datetime | None = None
    experience: str = ""
    degree: str = ""
    industry: str = ""
    welfare: list[str] = Field(default_factory=list)
    bossName: str = ""
    bossTitle: str = ""

    @classmethod
    def from_entity(cls, entity: JobEntity) -> "JobOut":
        raw = entity.raw_json or {}
        return cls(
            id=entity.id,
            title=entity.title,
            aliases=entity.aliases,
            company=entity.company,
            size=entity.size,
            commute=entity.commute,
            family=entity.family,
            salary=entity.salary,
            parts=[JobPartOut.from_entity(part) for part in entity.parts],
            conditions=entity.conditions,
            negotiate=entity.negotiate,
            employment=entity.employment,
            recruit=entity.recruit,
            tags=entity.tags,
            reasons=entity.reasons,
            gaps=entity.gaps,
            duties=entity.duties,
            rest=entity.rest,
            atmosphere=entity.atmosphere,
            insider=entity.insider,
            channel=entity.channel,
            channelOk=entity.channel_ok,
            risk=entity.risk,
            riskText=entity.risk_text,
            extra=entity.extra,
            recommend=entity.recommend,
            source=entity.source,
            externalId=entity.external_id,
            sourceUrl=entity.source_url,
            jd=entity.jd,
            firstSeenAt=entity.first_seen_at,
            lastSeenAt=entity.last_seen_at,
            experience=str(raw.get("experience") or ""),
            degree=str(raw.get("degree") or ""),
            industry=str(raw.get("industry") or ""),
            welfare=[str(item) for item in (raw.get("welfare") or []) if item],
            bossName=str(raw.get("bossName") or ""),
            bossTitle=str(raw.get("bossTitle") or ""),
        )


class JobIngestItem(BaseModel):
    externalId: str = Field(min_length=1, max_length=56)
    title: str = Field(min_length=1, max_length=160)
    company: str = ""
    salary: str = ""
    area: str = ""
    experience: str = ""
    degree: str = ""
    scale: str = ""
    stage: str = ""
    industry: str = ""
    tags: list[str] = Field(default_factory=list)
    welfare: list[str] = Field(default_factory=list)
    bossName: str = ""
    bossTitle: str = ""
    jd: str = ""
    url: str = ""
    recruit: str = ""
    raw: dict = Field(default_factory=dict)

    def to_entity(self, source: str) -> JobEntity:
        return JobEntity(
            id=f"{source}-{self.externalId}",
            title=self.title,
            company=self.company,
            size=self.scale,
            commute=self.area,
            family="",
            salary=self.salary,
            employment="direct",
            recruit=_normalize_recruit(self.recruit),
            tags=list(self.tags),
            reasons=[],
            gaps=[],
            duties=[],
            aliases=[],
            conditions=[],
            negotiate=[],
            rest="",
            atmosphere="",
            insider="",
            channel=self.url,
            channel_ok=True,
            risk="low",
            risk_text=" ".join(
                part for part in (self.bossName, self.bossTitle) if part
            ),
            extra="",
            recommend=False,
            parts=[],
            source=source,
            external_id=self.externalId,
            source_url=self.url,
            jd=self.jd,
            raw_json=dict(self.raw),
        )


class JobIngestRequest(BaseModel):
    source: str = Field(default="boss", min_length=1, max_length=24)
    items: list[JobIngestItem] = Field(default_factory=list)


class JobIngestResult(BaseModel):
    received: int
    inserted: int
    updated: int


class JobCollectPlanRequest(BaseModel):
    query: str = ""
    direction: str = ""
    city: str = "北京"
    keywords: list[str] = Field(default_factory=list)


class JobCollectPlanResult(BaseModel):
    keywords: list[str]


def _normalize_recruit(value: str) -> str:
    text = value.strip().lower()
    if text in {"campus", "social", "internship"}:
        return text
    if "实习" in value:
        return "internship"
    if "校" in value or "应届" in value:
        return "campus"
    return "social"
