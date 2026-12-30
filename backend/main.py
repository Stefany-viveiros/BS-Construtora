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

from database_migrations import migrate_schema
from routes.auth import router as auth_router
from routes.orcamentos import router as orcamentos_router


load_dotenv()
migrate_schema()

APP_ENV = os.getenv("APP_ENV", "development").strip().lower()


def api_documentation_enabled(app_env: str) -> bool:
    """Keep interactive API documentation out of public production deployments."""
    return app_env not in {"production", "prod"}


docs_enabled = api_documentation_enabled(APP_ENV)
app = FastAPI(
    title="BS Construtora API",
    version="1.1.0",
    description="API REST do site institucional da BS Construtora",
    docs_url="/docs" if docs_enabled else None,
    redoc_url="/redoc" if docs_enabled else None,
    openapi_url="/openapi.json" if docs_enabled else None,
)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add baseline browser security headers to API responses."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()",
        )
        response.headers.setdefault("Cache-Control", "no-store")
        if APP_ENV in {"production", "prod"}:
            response.headers.setdefault(
                "Strict-Transport-Security",
                "max-age=31536000; includeSubDomains",
            )
        return response


class SensitiveEndpointRateLimitMiddleware(BaseHTTPMiddleware):
    """Process-local protection for public form submissions and admin login.

    For multi-worker or multi-instance deployments, replace this with a
    shared limiter (for example Redis) before exposing the API publicly.
    The client address is taken from the ASGI connection, never from an
    untrusted X-Forwarded-For header.
    """

    WINDOWS = {
        "/api/orcamentos": (5, timedelta(minutes=1)),
        "/api/auth/login": (5, timedelta(minutes=15)),
    }
    MAX_TRACKED_KEYS = 10_000

    def __init__(self, app):
        super().__init__(app)
        self._requests = defaultdict(deque)
        self._lock = Lock()

    async def dispatch(self, request: Request, call_next):
        if getattr(request.app.state, "testing", False):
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
            attempts = self._requests.get(key)
            if attempts is None:
                # Bound memory use under traffic from many distinct addresses.
                if len(self._requests) >= self.MAX_TRACKED_KEYS:
                    for tracked_key, tracked_attempts in list(self._requests.items()):
                        tracked_window = self.WINDOWS.get(tracked_key[0], (0, timedelta(0)))[1]
                        while tracked_attempts and tracked_attempts[0] <= now - tracked_window:
                            tracked_attempts.popleft()
                        if not tracked_attempts:
                            self._requests.pop(tracked_key, None)
                    # Keep the in-memory map bounded even during a distributed
                    # source-address flood; evict the oldest bucket if necessary.
                    if len(self._requests) >= self.MAX_TRACKED_KEYS:
                        oldest_key = min(
                            self._requests,
                            key=lambda tracked_key: self._requests[tracked_key][0]
                            if self._requests[tracked_key]
                            else datetime.min.replace(tzinfo=timezone.utc),
                        )
                        self._requests.pop(oldest_key, None)
                attempts = self._requests[key]

            while attempts and attempts[0] <= cutoff:
                attempts.popleft()

            if len(attempts) >= limit:
                retry_after = max(
                    1,
                    int((attempts[0] + window - now).total_seconds()),
                )
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Muitas tentativas. Aguarde antes de tentar novamente."},
                    headers={"Retry-After": str(retry_after)},
                )

            attempts.append(now)

        return await call_next(request)


app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(SensitiveEndpointRateLimitMiddleware)

# Allow a comma-separated allowlist for deployments with more than one
# trusted frontend origin. Wildcards are intentionally not accepted.
from urllib.parse import urlsplit


def parse_allowed_origins(configured_origins: str, app_env: str) -> list[str]:
    """Validate an explicit list of browser origins for the CORS allowlist."""
    origins = [
        origin.strip().rstrip("/")
        for origin in configured_origins.split(",")
        if origin.strip()
    ]
    if not origins:
        raise RuntimeError("Configure FRONTEND_URL ou FRONTEND_URLS com origens explícitas.")

    normalized = []
    for origin in origins:
        try:
            parsed = urlsplit(origin)
            hostname = parsed.hostname
            # Accessing .port also validates malformed and out-of-range ports.
            parsed.port
        except ValueError as exc:
            raise RuntimeError("Origem CORS inválida.") from exc

        if (
            any(character.isspace() for character in origin)
            or "\\" in origin
            or "*" in origin
            or parsed.scheme not in {"http", "https"}
            or not parsed.netloc
            or not hostname
            or parsed.netloc.endswith(":")
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
        ):
            raise RuntimeError(
                "Cada origem CORS deve conter apenas esquema e domínio, sem caminhos ou curingas."
            )
        if app_env in {"production", "prod"} and parsed.scheme != "https":
            raise RuntimeError("As origens CORS de produção devem usar HTTPS.")
        if app_env in {"production", "prod"} and hostname.lower() in {
            "localhost", "127.0.0.1", "::1"
        }:
            raise RuntimeError("Origens locais não são permitidas na configuração CORS de produção.")
        normalized.append(f"{parsed.scheme}://{parsed.netloc}")

    return normalized


configured_origins = os.getenv("FRONTEND_URLS") or os.getenv(
    "FRONTEND_URL", "http://localhost:5173"
)
allowed_origins = parse_allowed_origins(
    configured_origins,
    APP_ENV,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "service": "BS Construtora API",
        "time": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/servicos")
def servicos():
    return {
        "items": [
            "Construção Residencial",
            "Obras Comerciais",
            "Reformas em Geral",
            "Pisos e Revestimentos",
            "Instalações Elétricas",
            "Pintura e Acabamento",
        ]
    }


app.include_router(auth_router)
app.include_router(orcamentos_router)
