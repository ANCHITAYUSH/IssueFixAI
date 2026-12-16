import os

import asyncio

from contextlib import asynccontextmanager

from fastapi import FastAPI

from fastapi.middleware.cors import CORSMiddleware

from api.routes import router as issue_router

from api.job_routes import router as job_router

from api.history_routes import router as history_router

from api.schemas import HealthResponse

from jobs.job_manager import JobManager

from jobs.job_store import JobStore

from database.connection import (
    engine,
    check_database_connection
)

from exceptions.error_handlers import (
    register_exception_handlers
)

from exceptions.error_mapper import map_exception


@asynccontextmanager
async def lifespan(app):
    """
    Manage database and background worker resources.
    """

    manager = None

    try:

        # ==================================
        # DATABASE STARTUP
        # ==================================

        # Verify PostgreSQL connectivity.
        connected = await asyncio.to_thread(
            check_database_connection
        )

        if not connected:

            raise RuntimeError(
                "Database connection failed"
            )

        print(
            "PostgreSQL connection successful",
            flush=True
        )

        # Initialize the persistent job store.
        store = JobStore()

        # Recover jobs interrupted by a
        # previous application process.
        recovered = await asyncio.to_thread(

            store.recover_interrupted_jobs
        )

        print(

            f"Recovered interrupted jobs: {recovered}",

            flush=True
        )

        # ==================================
        # BACKGROUND JOB MANAGER
        # ==================================

        # Inject the PostgreSQL-backed store.
        manager = JobManager(
            store=store
        )

        app.state.job_manager = manager

        print(
            "IssueFix AI V0.8.0 started",
            flush=True
        )

        # Allow FastAPI to accept requests.
        yield

    finally:

        # ==================================
        # APPLICATION SHUTDOWN
        # ==================================

        # Wait for accepted jobs to finish.
        if manager is not None:

            await asyncio.to_thread(
                manager.shutdown
            )

        # Release pooled database connections.
        await asyncio.to_thread(
            engine.dispose
        )

        print(
            "IssueFix AI stopped",
            flush=True
        )


# ==========================================
# APPLICATION INITIALIZATION
# ==========================================

app = FastAPI(

    title="IssueFix AI API",

    description=(
        "AI-powered GitHub issue analysis "
        "with persistent PostgreSQL history."
    ),

    version="0.8.0",

    lifespan=lifespan
)


# Register centralized exception handlers.
register_exception_handlers(app)


# ==========================================
# CORS CONFIGURATION
# ==========================================

# Read permitted frontend URLs from environment variables.
allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

# Allow requests from configured frontend applications.
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    expose_headers=[
        "Retry-After",
        "Content-Disposition",
    ],
)

# ==========================================
# GENERAL ENDPOINTS
# ==========================================

@app.get("/")
def root():
    """
    Return application information.
    """

    return {

        "service": "IssueFix AI",

        "version": "0.8.0",

        "status": "running",

        "documentation": "/docs",

        "health": "/health",

        "readiness": "/ready",

        "history": "/api/v1/history"
    }


@app.get(
    "/health",
    response_model=HealthResponse
)
def health_check():
    """
    Liveness check.

    Confirms the API process is running.
    """

    return {

        "status": "healthy",

        "service": "IssueFix AI",

        "version": "0.8.0"
    }


@app.get("/ready")
def readiness_check():
    """
    Readiness check.

    Confirms PostgreSQL is reachable.
    """

    try:

        check_database_connection()

        return {

            "status": "ready",

            "database": "connected"
        }

    except Exception as error:

        mapped = map_exception(error)

        if mapped is error:

            raise

        raise mapped from error


# ==========================================
# REGISTER API ROUTERS
# ==========================================

app.include_router(issue_router)

app.include_router(job_router)

app.include_router(history_router)
