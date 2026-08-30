from redis import Redis
from rq import Worker

from core.config import settings
from core.database.session import init_db

if __name__ == "__main__":
    init_db()
    redis_conn = Redis.from_url(settings.redis_url)
    Worker(["osint_scans"], connection=redis_conn).work()
