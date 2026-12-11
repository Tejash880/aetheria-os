from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import init_db
from app.routers import ai, auth, billing, nutrition, sync, training

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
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
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(nutrition.router)
app.include_router(training.router)
app.include_router(ai.router)
app.include_router(billing.router)
app.include_router(sync.router)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "aetheria-api", "billing_provider": settings.billing_provider}
