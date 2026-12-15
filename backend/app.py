
import asyncio

from contextlib import asynccontextmanager

from fastapi import FastAPI

from fastapi.middleware.cors import CORSMiddleware

from api.routes import router as issue_router

from api.job_routes import router as job_router

from api.schemas import HealthResponse

from jobs.job_manager import JobManager

from exceptions.error_handlers import (
    register_exception_handlers
)


@asynccontextmanager
async def lifespan(app):
    """
    Manage resources during application startup
    and shutdown.
    """

    # ======================================
    # APPLICATION STARTUP
    # ======================================

    # Create one job manager per server process.
    app.state.job_manager = JobManager()

    print(
        "IssueFix AI background manager started"
    )

    try:

        # Allow FastAPI to process requests.
        yield

    finally:

        # ==================================
        # APPLICATION SHUTDOWN
        # ==================================

        # Shut down the worker pool without
        # blocking the asyncio event loop.
        await asyncio.to_thread(
            app.state.job_manager.shutdown
        )

        print(
            "IssueFix AI background manager stopped"
        )


# Initialize the FastAPI application.
app = FastAPI(

    title="IssueFix AI API",

    description=(
        "AI-powered GitHub issue analysis using "
        "hybrid RAG, agentic investigation, "
        "structured outputs and background jobs."
    ),

    version="0.7.1",

    lifespan=lifespan
)


# Register centralized exception handlers.
register_exception_handlers(app)


# ==============================================
# CORS CONFIGURATION
# ==============================================

# Allow our future React development server
# to communicate with FastAPI.
app.add_middleware(

    CORSMiddleware,

    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],

    allow_credentials=False,

    allow_methods=[
        "GET",
        "POST"
    ],

    allow_headers=[
        "Content-Type"
    ],

    expose_headers=[
        "Retry-After",
        "Content-Disposition"
    ]
)


# ==============================================
# GENERAL ENDPOINTS
# ==============================================

@app.get("/")
def root():
    """
    Return basic application information.
    """

    return {
        "service": "IssueFix AI",
        "version": "0.7.1",
        "status": "running",
        "documentation": "/docs",
        "health": "/health"
    }


@app.get(
    "/health",
    response_model=HealthResponse
)
def health_check():
    """
    Confirm that the API process is running.
    """

    return {
        "status": "healthy",
        "service": "IssueFix AI",
        "version": "0.7.1"
    }


# ==============================================
# REGISTER API ROUTERS
# ==============================================

# Register synchronous analysis endpoints.
app.include_router(issue_router)

# Register background job endpoints.
app.include_router(job_router)
