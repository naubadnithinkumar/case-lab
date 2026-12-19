from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .cases_service import seed_samples
from .config import get_settings
from .db import close_client, ensure_indexes, get_db
from .routers import ai, cases, me, meta

MAX_BODY_BYTES = 8_000_000


@asynccontextmanager
async def lifespan(_: FastAPI):
    db = get_db()
    await ensure_indexes(db)
    await seed_samples(db)
    yield
    await close_client()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="CaseLab API", version="0.1.0", lifespan=lifespan, docs_url=None if settings.environment == "production" else "/docs", redoc_url=None)
    @app.middleware("http")
    async def limit_body(request: Request, call_next):
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > MAX_BODY_BYTES:
            return JSONResponse({"detail": "Request body too large"}, status_code=413)
        return await call_next(request)

    # Added last so CORS headers also appear on rejected requests.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-LLM-Key", "X-LLM-Model"],
    )

    for module in (meta, me, cases, ai):
        app.include_router(module.router, prefix="/api")
    return app


app = create_app()
