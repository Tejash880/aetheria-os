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

_RATE_BUCKETS: dict[tuple[str, str], list[float]] = defaultdict(list)


def _apply_security_headers(response: Response, path: str) -> Response:
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(self), microphone=(self), geolocation=()"
    if path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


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

    if path.startswith("/api/auth/") or path.startswith("/api/ai/"):
        prefix = "/api/auth/" if path.startswith("/api/auth/") else "/api/ai/"
        now = time.monotonic()
        bucket = [t for t in _RATE_BUCKETS[(client_ip, prefix)] if now - t < 60.0]
        if len(bucket) >= 30:
            resp = JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Retry shortly."},
                headers={"Retry-After": "60"},
            )
            return _apply_security_headers(resp, path)
        bucket.append(now)
        _RATE_BUCKETS[(client_ip, prefix)] = bucket

    response: Response = await call_next(request)
    return _apply_security_headers(response, path)


app.include_router(auth.router)
app.include_router(nutrition.router)
app.include_router(training.router)
app.include_router(ai.router)
app.include_router(billing.router)
app.include_router(sync.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "aetheria-api"}
