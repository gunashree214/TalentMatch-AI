import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from routers.auth import router as auth_router
from routers.resumes import router as resume_router
from routers.jobs import router as jobs_router
from routers.matching import router as matching_router
from routers.applications import router as applications_router
from routers.dashboard import router as dashboard_router
from services.auth_service import get_jwt_secret
from services.database_service import check_database_connection

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("talentmatch")


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_jwt_secret()
    from database.init_db import initialize_database

    initialize_database()
    logger.info("TalentMatch API started")
    yield
    logger.info("TalentMatch API stopped")


app = FastAPI(
    title="TalentMatch AI",
    description="AI-powered Resume and Job Matching System",
    version="2.0.0",
    lifespan=lifespan,
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "FRONTEND_URL",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(resume_router)
app.include_router(jobs_router)
app.include_router(matching_router)
app.include_router(applications_router)
app.include_router(dashboard_router)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def home():
    return {
        "message": "Welcome to TalentMatch AI",
        "status": "Running successfully"
    }


@app.get("/health")
def health_check():
    try:
        check_database_connection()
    except SQLAlchemyError as error:
        logger.exception("Database health check failed: %s", error)
        raise HTTPException(status_code=503, detail="Database unavailable") from error

    return {
        "status": "healthy",
        "service": "TalentMatch AI",
        "version": app.version,
    }