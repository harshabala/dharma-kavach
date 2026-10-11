from fastapi import APIRouter, Response
from redis import Redis
from sqlalchemy import text

from app.config import settings
from app.database import engine

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "dharma-kavach"}


@router.get("/ready")
def ready(response: Response) -> dict:
    checks: dict[str, str] = {}
    ok = True

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception as exc:  # noqa: BLE001 — surface readiness, not internals
        ok = False
        checks["database"] = "error"
        checks["database_error"] = type(exc).__name__

    try:
        client = Redis.from_url(settings.redis_url, socket_connect_timeout=1)
        client.ping()
        checks["redis"] = "ok"
        client.close()
    except Exception as exc:  # noqa: BLE001
        ok = False
        checks["redis"] = "error"
        checks["redis_error"] = type(exc).__name__

    payload = {"status": "ok" if ok else "not_ready", "checks": checks}
    if not ok:
        response.status_code = 503
    return payload
