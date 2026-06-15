from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routes.documents import router as documents_router

app = FastAPI(
    title="TrustTrace API",
    description="AI-powered Document Forgery Detection System - Phase 1",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents_router)


@app.get("/health")
def health_check() -> dict:
    return {"status": "ok", "service": "trusttrace-api"}
