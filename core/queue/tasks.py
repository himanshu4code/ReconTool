import asyncio
from datetime import datetime

from redis import Redis
from rq import Queue

from core.config import settings
from core.database.models import OSINTResultRecord, ScanJob
from core.database.session import SessionLocal
from modules.osint.domain import DomainOSINT
from modules.osint.email import EmailOSINT
from modules.osint.social import SocialOSINT
from modules.osint.username import UsernameOSINT

_redis = Redis.from_url(settings.redis_url)
queue = Queue("osint_scans", connection=_redis)

_MODULES = {
    "username": UsernameOSINT,
    "domain": DomainOSINT,
    "email": EmailOSINT,
    "social": SocialOSINT,
}


def enqueue_scan(target: str, target_type: str) -> str:
    """Create a ScanJob row and enqueue the corresponding OSINT module run."""
    if target_type not in _MODULES:
        raise ValueError(
            f"unsupported target_type '{target_type}', expected one of {sorted(_MODULES)}"
        )

    db = SessionLocal()
    try:
        job = ScanJob(target=target, target_type=target_type, status="pending")
        db.add(job)
        db.commit()
        db.refresh(job)
        job_id = job.id
    finally:
        db.close()

    queue.enqueue(run_scan, job_id, target, target_type, job_timeout=600)
    return job_id


def run_scan(job_id: str, target: str, target_type: str) -> None:
    """Worker-side entrypoint: run the OSINT module and persist its result."""
    db = SessionLocal()
    try:
        job = db.get(ScanJob, job_id)
        if job is None:
            return
        job.status = "running"
        db.commit()

        module = _MODULES[target_type]()
        try:
            result = asyncio.run(module.run(target))
        except Exception as exc:  # module/tooling failure, surfaced on the job
            job.status = "failed"
            job.error = str(exc)
            job.finished_at = datetime.utcnow()
            db.commit()
            return

        db.add(
            OSINTResultRecord(
                job_id=job.id,
                source=result.source,
                target=result.target,
                data=result.data,
                confidence=result.confidence,
            )
        )
        job.status = "done"
        job.finished_at = datetime.utcnow()
        db.commit()
    finally:
        db.close()
