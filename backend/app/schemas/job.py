from pydantic import BaseModel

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

    @classmethod
    def from_entity(cls, entity: JobEntity) -> "JobOut":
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
        )
