# Profiler Toolkit

Open-source recon toolkit: passive/semi-active OSINT collection, entity
correlation across results, and a dashboard to run scans and browse the
resulting graph.

```
core/
  config.py            # settings (env-driven)
  database/            # SQLAlchemy models + session
  queue/                # Redis/RQ job enqueue + worker
modules/
  osint/                # username, domain, email, social collectors
  correlation/          # entity resolution + graph construction
  dashboard/            # FastAPI app + UI
```

## Scope

This toolkit does **passive and semi-active OSINT** (WHOIS/DNS lookups,
public-profile existence checks, third-party CLI wrappers like `sherlock`
and `holehe`) and **correlates** the results into entities and a graph.

It intentionally does **not** include persona generation, automated
platform login, anti-bot-detection browser automation, or auto-messaging
of targets. If you need outreach on top of this, build it as a
human-operated tool against accounts you actually own and disclose as
automated/operated by you — not synthetic identities.

## Running locally

```bash
cp .env.example .env
docker compose up --build
```

Dashboard: http://localhost:8000

## Running without Docker

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# optional, for the username/email modules:
pip install sherlock-project holehe

export PROFILER_DATABASE_URL=postgresql+psycopg2://profiler:profiler@localhost:5432/profiler
export PROFILER_REDIS_URL=redis://localhost:6379/0

uvicorn modules.dashboard.app:app --reload   # terminal 1
python -m core.queue.worker                  # terminal 2
```

## API

- `POST /api/scans {target, target_type}` — enqueue a scan (`target_type` is
  `username`, `domain`, `email`, or `social`)
- `GET /api/scans` — list recent jobs
- `GET /api/scans/{id}` — job status + results
- `POST /api/correlate` — re-derive entities from all stored OSINT results
- `GET /api/entities` — list resolved entities
- `GET /api/graph` — entity/identifier graph as node-link JSON

## Notes

- `modules/osint/username.py` and `modules/osint/email.py` shell out to the
  `sherlock` and `holehe` CLIs — install them separately if you want those
  modules functional. The rest of the toolkit works without them.
- Every OSINT module self-throttles via `OSINTModule._throttle()`; tune
  `rate_limit_per_min` per module as needed.
- Schema is created via `Base.metadata.create_all()` on startup. See
  `core/database/migrations/README.md` if you need real migrations later.
