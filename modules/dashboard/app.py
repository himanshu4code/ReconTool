from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from core.database.models import EntityRecord, OSINTResultRecord, ScanJob
from core.database.session import SessionLocal, init_db
from core.queue.tasks import enqueue_scan
from modules.correlation.entity_resolver import Entity, EntityResolver
from modules.correlation.graph import build_entity_graph, graph_to_json

app = FastAPI(title="Profiler Toolkit Dashboard")
templates = Jinja2Templates(directory="modules/dashboard/templates")


class ScanRequest(BaseModel):
    target: str
    target_type: str  # username | domain | email | social


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/scans")
def create_scan(req: ScanRequest):
    try:
        job_id = enqueue_scan(req.target, req.target_type)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"job_id": job_id}


@app.get("/api/scans")
def list_scans(limit: int = 50):
    db = SessionLocal()
    try:
        jobs = db.query(ScanJob).order_by(ScanJob.created_at.desc()).limit(limit).all()
        return [
            {
                "id": j.id,
                "target": j.target,
                "target_type": j.target_type,
                "status": j.status,
                "created_at": j.created_at.isoformat() if j.created_at else None,
            }
            for j in jobs
        ]
    finally:
        db.close()


@app.get("/api/scans/{job_id}")
def get_scan(job_id: str):
    db = SessionLocal()
    try:
        job = db.get(ScanJob, job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="scan job not found")
        return {
            "id": job.id,
            "target": job.target,
            "target_type": job.target_type,
            "status": job.status,
            "error": job.error,
            "results": [
                {
                    "source": r.source,
                    "target": r.target,
                    "data": r.data,
                    "confidence": r.confidence,
                }
                for r in job.results
            ],
        }
    finally:
        db.close()


@app.post("/api/correlate")
def run_correlation():
    """Re-derives the entity table from all stored OSINT results."""
    db = SessionLocal()
    try:
        records = db.query(OSINTResultRecord).all()
        resolver = EntityResolver()
        for record in records:
            resolver.ingest_osint_result(record)
        entities = resolver.resolve_all()

        db.query(EntityRecord).delete()
        for entity in entities.values():
            db.add(
                EntityRecord(
                    id=entity.id,
                    canonical_name=entity.canonical_name,
                    aliases=entity.aliases,
                    emails=entity.emails,
                    usernames=entity.usernames,
                    phone_numbers=entity.phone_numbers,
                    domains=entity.domains,
                    locations=entity.locations,
                    platforms=entity.platforms,
                    confidence=entity.confidence,
                )
            )
        db.commit()
        return {"entity_count": len(entities)}
    finally:
        db.close()


@app.get("/api/entities")
def list_entities():
    db = SessionLocal()
    try:
        entities = db.query(EntityRecord).all()
        return [
            {
                "id": e.id,
                "canonical_name": e.canonical_name,
                "emails": e.emails,
                "usernames": e.usernames,
                "domains": e.domains,
                "confidence": e.confidence,
            }
            for e in entities
        ]
    finally:
        db.close()


@app.get("/api/graph")
def get_graph():
    db = SessionLocal()
    try:
        records = db.query(EntityRecord).all()
        entities = {
            r.id: Entity(
                id=r.id,
                canonical_name=r.canonical_name or "",
                aliases=r.aliases or [],
                emails=r.emails or [],
                usernames=r.usernames or [],
                phone_numbers=r.phone_numbers or [],
                domains=r.domains or [],
                locations=r.locations or [],
                platforms=r.platforms or {},
                confidence=r.confidence or 0.0,
            )
            for r in records
        }
        graph = build_entity_graph(entities)
        return graph_to_json(graph)
    finally:
        db.close()
