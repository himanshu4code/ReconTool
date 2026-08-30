import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, JSON, String, Text
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


def _uuid() -> str:
    return str(uuid.uuid4())


class ScanJob(Base):
    """A single OSINT scan request against one target."""

    __tablename__ = "scan_jobs"

    id = Column(String, primary_key=True, default=_uuid)
    target = Column(String, nullable=False, index=True)
    target_type = Column(String, nullable=False)  # username | domain | email | social
    status = Column(String, nullable=False, default="pending")  # pending|running|done|failed
    created_at = Column(DateTime, default=datetime.utcnow)
    finished_at = Column(DateTime, nullable=True)
    error = Column(Text, nullable=True)

    results = relationship(
        "OSINTResultRecord", back_populates="job", cascade="all, delete-orphan"
    )


class OSINTResultRecord(Base):
    """A single module's result for a scan job."""

    __tablename__ = "osint_results"

    id = Column(String, primary_key=True, default=_uuid)
    job_id = Column(String, ForeignKey("scan_jobs.id"), nullable=False)
    source = Column(String, nullable=False)
    target = Column(String, nullable=False, index=True)
    data = Column(JSON, nullable=False, default=dict)
    confidence = Column(Float, default=1.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    job = relationship("ScanJob", back_populates="results")


class EntityRecord(Base):
    """A resolved entity produced by the correlation module."""

    __tablename__ = "entities"

    id = Column(String, primary_key=True, default=_uuid)
    canonical_name = Column(String, default="")
    aliases = Column(JSON, default=list)
    emails = Column(JSON, default=list)
    usernames = Column(JSON, default=list)
    phone_numbers = Column(JSON, default=list)
    domains = Column(JSON, default=list)
    locations = Column(JSON, default=list)
    platforms = Column(JSON, default=dict)
    confidence = Column(Float, default=0.0)
    last_updated = Column(DateTime, default=datetime.utcnow)
