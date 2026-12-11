from collections import defaultdict
from contextlib import asynccontextmanager
import time

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.database import init_db
from app.core.security import assert_secure_config
from app.routers import ai, auth, billing, nutrition, sync, training

settings = get_settings()

# Sliding-window rate limit buckets keyed by (client_ip, path_prefix)
_RATE_BUCKETS: dict[tuple[str, str], list[float]] = defaultdict(list)


@asynccontextmanager
async def lifespan(_: FastAPI):
    assert_secure_config()
    await init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Signature"],
)


@app.middleware("http")
async def security_headers_and_rate_limit(request: Request, call_next) -> Response:
    path = request.url.path
    client_ip = request.client.host if request.client else "unknown"

    # Rate limit sensitive auth and AI endpoints (30 req / 60s per IP)
    if path.startswith("/api/auth/") or path.startswith("/api/ai/"):
        prefix = "/api/auth/" if path.startswith("/api/auth/") else "/api/ai/"
        now = time.monotonic()
        bucket = [t for t in _RATE_BUCKETS[(client_ip, prefix)] if now - t < 60.0]
        if len(bucket) >= 30:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Retry shortly."},
                headers={"Retry-After": "60"},
            )
        bucket.append(now)
        _RATE_BUCKETS[(client_ip, prefix)] = bucket

    response: Response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(self), microphone=(self), geolocation=()"
    if path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


app.include_router(auth.router)
app.include_router(nutrition.router)
app.include_router(training.router)
app.include_router(ai.router)
app.include_router(billing.router)
app.include_router(sync.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "aetheria-api"}
