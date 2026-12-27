"""FastAPI application factory."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1 import auth, circle, game, internet_calls, lanes, player, practice, quest_builder, voice
from app.core.config import get_settings
from app.core.errors import install_error_handlers
from app.core.logging import RequestContextMiddleware, configure_logging
from app.db.session import get_db


def create_app() -> FastAPI:
    settings = get_settings()
    configure_logging()
    docs = settings.expose_docs
    app = FastAPI(title="Ascend API", version="1.0.0",
                  docs_url="/api/docs" if docs else None, redoc_url=None,
                  openapi_url="/api/v1/openapi.json" if docs else None)
    app.add_middleware(RequestContextMiddleware)
    if settings.cors_origins:
        app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
                           allow_methods=["*"], allow_headers=["*"])
    install_error_handlers(app)

    v1 = APIRouter(prefix="/api/v1")
    v1.include_router(auth.router)
    v1.include_router(player.router)
    v1.include_router(game.router)
    v1.include_router(voice.router)
    v1.include_router(practice.router)
    v1.include_router(internet_calls.router)
    v1.include_router(quest_builder.router)
    v1.include_router(lanes.router)
    v1.include_router(circle.router)
    if settings.uat_tools:
        from app.api.v1 import uat
        v1.include_router(uat.router)

        @app.get("/robots.txt", include_in_schema=False)      # a testing copy is never for crawlers
        def robots():
            return PlainTextResponse("User-agent: *\nDisallow: /\n")

        @app.middleware("http")
        async def no_index(request, call_next):
            response = await call_next(request)
            response.headers["X-Robots-Tag"] = "noindex, nofollow, noarchive"
            return response

    @v1.get("/health", tags=["system"])
    def health():
        return {"status": "ok"} | ({"uat": True} if settings.uat_tools else {})

    @v1.get("/ready", tags=["system"])
    def ready(db: Session = Depends(get_db, scope="function")):
        db.execute(text("select 1"))
        return {"status": "ready"}

    app.include_router(v1)

    if settings.static_dir and Path(settings.static_dir).exists():
        static = Path(settings.static_dir)
        app.mount("/assets", StaticFiles(directory=static / "assets"), name="assets")

        @app.get("/{path:path}", include_in_schema=False)
        def spa(path: str):
            target = static / path
            if path and target.is_file() and static in target.resolve().parents:
                return FileResponse(target)
            return FileResponse(static / "index.html")
    return app


app = create_app()
