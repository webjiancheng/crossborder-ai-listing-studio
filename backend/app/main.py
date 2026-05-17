from fastapi import FastAPI

from app.db import Base, engine
from app.api.router import api_router
from app.db.session import SessionLocal
from app.services.membership_service import MembershipService


def create_app() -> FastAPI:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as session:
        MembershipService().ensure_default_plans(session)
    app = FastAPI(
        title="Cross-border Product AI Listing System",
        version="0.1.0",
    )
    app.include_router(api_router)
    return app


app = create_app()
