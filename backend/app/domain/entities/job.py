from dataclasses import dataclass, field
from datetime import datetime


@dataclass(slots=True)
class JobPartEntity:
    label: str
    value: str


@dataclass(slots=True)
class JobEntity:
    id: str
    title: str
    company: str
    size: str
    commute: str
    family: str
    salary: str
    employment: str
    recruit: str
    tags: list[str]
    reasons: list[str]
    gaps: list[str]
    duties: list[str]
    aliases: list[str]
    conditions: list[str]
    negotiate: list[str]
    rest: str
    atmosphere: str
    insider: str
    channel: str
    channel_ok: bool
    risk: str
    risk_text: str
    extra: str
    recommend: bool
    parts: list[JobPartEntity]
    source: str = "manual"
    external_id: str = ""
    source_url: str = ""
    jd: str = ""
    raw_json: dict = field(default_factory=dict)
    first_seen_at: datetime | None = None
    last_seen_at: datetime | None = None
