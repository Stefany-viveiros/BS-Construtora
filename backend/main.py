import os
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from threading import Lock

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from database import engine
from database_migrations import migrate_schema
from models import Base
from routes.auth import router as auth_router
from routes.orcamentos import router as orcamentos_router


load_dotenv()
Base.metadata.create_all(bind=engine)
migrate_schema()

app = FastAPI(
    title="BS Construtora API",
    version="1.1.0",
    description="API REST do site institucional da BS Construtora",
)

class SensitiveEndpointRateLimitMiddleware(BaseHTTPMiddleware):
    """Process-local protection for public form submissions and admin login.

    For multi-worker or multi-instance deployments, replace this with a
    shared limiter (for example Redis) before exposing the API publicly.
    """
    WINDOWS = {
        "/api/orcamentos": (5, timedelta(minutes=1)),
        "/api/auth/login": (5, timedelta(minutes=15)),
    }

    def __init__(self, app):
        super().__init__(app)
        self._requests = defaultdict(deque)
        self._lock = Lock()

    async def dispatch(self, request: Request, call_next):
        if getattr(request.app.state, 'testing', False):
            return await call_next(request)
        rule = self.WINDOWS.get(request.url.path)
        if request.method != "POST" or rule is None:
            return await call_next(request)

        limit, window = rule
        client_ip = request.client.host if request.client else "unknown"
        key = (request.url.path, client_ip)
        now = datetime.now(timezone.utc)
        cutoff = now - window

        with self._lock:
            attempts = self._requests[key]
            while attempts and attempts[0] <= cutoff:
                attempts.popleft()
            if len(attempts) >= limit:
                retry_after = max(1, int((attempts[0] + window - now).total_seconds()))
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Muitas tentativas. Aguarde antes de tentar novamente."},
                    headers={"Retry-After": str(retry_after)},
                )
            attempts.append(now)

        return await call_next(request)


app.add_middleware(SensitiveEndpointRateLimitMiddleware)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_URL", "http://localhost:5173")],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "BS Construtora API",
        "time": datetime.now().isoformat(),
    }


@app.get("/api/servicos")
def servicos():
    return {
        "items": [
            "Construção residencial",
            "Reformas",
            "Clínicas odontológicas",
            "Obras comerciais",
            "Transformação de espaços",
        ]
    }


app.include_router(auth_router)
app.include_router(orcamentos_router)
