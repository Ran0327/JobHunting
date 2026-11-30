import asyncio
import json
from pathlib import Path

from sqlalchemy import select

from app.db.models.job import Job, JobSalaryPart
from app.db.session import session_factory

JOBS_FILE = Path(__file__).parent / "seed_data" / "jobs.json"

EMPLOYMENT_MAP = {
    "直招": "direct",
    "外包": "outsourced",
    "中介": "agency",
    "实习": "internship",
    "培训": "training",
}
RECRUIT_MAP = {"校招": "campus", "社招": "social", "实习": "internship"}
RISK_MAP = {"低": "low", "中": "medium", "高": "high"}


async def seed_jobs() -> int:
    data = json.loads(JOBS_FILE.read_text(encoding="utf-8"))
    async with session_factory() as session:
        existing = set(await session.scalars(select(Job.id)))
        inserted = 0
        for item in data:
            if item["id"] in existing:
                continue
            job = Job(
                id=item["id"],
                title=item["title"],
                company=item["company"],
                size=item.get("size", ""),
                commute=item.get("commute", ""),
                family=item.get("family", ""),
                salary=item.get("salary", ""),
                employment=EMPLOYMENT_MAP.get(
                    item.get("employment", ""), "direct"
                ),
                recruit=RECRUIT_MAP.get(item.get("recruit", ""), "campus"),
                tags=item.get("tags", []),
                reasons=item.get("reasons", []),
                gaps=item.get("gaps", []),
                duties=item.get("duties", []),
                aliases=item.get("aliases", []),
                conditions=item.get("conditions", []),
                negotiate=item.get("negotiate", []),
                rest=item.get("rest", ""),
                atmosphere=item.get("atmosphere", ""),
                insider=item.get("insider", ""),
                channel=item.get("channel", ""),
                channel_ok=item.get("channelOk", True),
                risk=RISK_MAP.get(item.get("risk", ""), "low"),
                risk_text=item.get("riskText", ""),
                extra=item.get("extra", ""),
                recommend=item.get("recommend", False),
            )
            session.add(job)
            for position, part in enumerate(item.get("parts", [])):
                session.add(
                    JobSalaryPart(
                        job_id=item["id"],
                        position=position,
                        label=part["label"],
                        value=part["value"],
                    )
                )
            inserted += 1
        await session.commit()
    return inserted


async def main() -> None:
    inserted = await seed_jobs()
    print(f"seeded jobs: {inserted}")


if __name__ == "__main__":
    asyncio.run(main())
