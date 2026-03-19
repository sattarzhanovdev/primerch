from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import admin, analytics, designs, export, orders, products, render
from app.core.config import settings
from app.db.session import init_db


def create_app() -> FastAPI:
    application = FastAPI(
        title="Product Visualizer",
        version="0.1.0",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Session-Id"],
    )

    application.include_router(products.router, prefix="/api")
    application.include_router(designs.router, prefix="/api")
    application.include_router(render.router, prefix="/api")
    application.include_router(export.router, prefix="/api")
    application.include_router(orders.router, prefix="/api")
    application.include_router(analytics.router, prefix="/api")
    application.include_router(admin.router, prefix="/api")

    application.mount(
        "/media",
        StaticFiles(directory=str(settings.media_root)),
        name="media",
    )
    application.mount(
        "/",
        StaticFiles(directory=str(settings.static_root), html=True),
        name="static",
    )

    @application.get("/api/health")
    def health() -> dict:
        return {"ok": True}

    @application.on_event("startup")
    def _startup() -> None:
        init_db()

    return application


app = create_app()
