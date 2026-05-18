from collections.abc import Callable

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.core.errors import AppError, ErrorResponse
from app.db import Base, engine
from app.api.router import api_router
from app.db.session import PROJECT_ROOT, SessionLocal
from app.services.membership_service import MembershipService


def create_app(
    *,
    db_engine: Engine = engine,
    session_factory: Callable[[], Session] = SessionLocal,
) -> FastAPI:
    Base.metadata.create_all(bind=db_engine)
    (PROJECT_ROOT / "storage").mkdir(parents=True, exist_ok=True)
    with session_factory() as session:
        MembershipService().ensure_default_plans(session)
    app = FastAPI(
        title="Cross-border Product AI Listing System",
        version="0.1.0",
    )

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        payload = ErrorResponse.model_validate(
            {
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            }
        )
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump())

    @app.exception_handler(HTTPException)
    async def handle_http_error(_: Request, exc: HTTPException) -> JSONResponse:
        message = str(exc.detail)
        payload = ErrorResponse.model_validate(
            {
                "error": {
                    "code": "http_error",
                    "message": message,
                    "details": {"status_code": exc.status_code},
                }
            }
        )
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump())

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
        payload = ErrorResponse.model_validate(
            {
                "error": {
                    "code": "internal_server_error",
                    "message": "internal server error",
                    "details": {"reason": str(exc)},
                }
            }
        )
        return JSONResponse(status_code=500, content=payload.model_dump())

    app.include_router(api_router)
    app.mount("/storage", StaticFiles(directory=PROJECT_ROOT / "storage"), name="storage")

    @app.get("/health", tags=["system"])
    def root_health_check() -> dict[str, str | bool]:
        return {"ok": True, "status": "ok", "module": "project-architecture"}

    return app


app = create_app()
