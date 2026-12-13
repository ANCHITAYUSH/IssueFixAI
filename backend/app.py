
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router as issue_router
from api.schemas import HealthResponse


# Initialize the FastAPI application.
app = FastAPI(
    title="IssueFix AI API",

    description=(
        "An AI-powered GitHub issue analysis "
        "and code-fix generation platform using "
        "hybrid RAG and agentic investigation."
    ),

    version="0.6.0"
)


# Allow requests from the future React frontend.
# Vite normally runs on port 5173.
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]


# Configure Cross-Origin Resource Sharing.
app.add_middleware(
    CORSMiddleware,

    allow_origins=origins,

    # Authentication cookies are not currently used.
    allow_credentials=False,

    allow_methods=["GET", "POST"],

    allow_headers=["Content-Type"]
)


@app.get("/", tags=["General"])
def root():
    """
    Return basic application information.
    """

    return {
        "service": "IssueFix AI",

        "version": "0.6.0",

        "status": "running",

        "documentation": "/docs",

        "health": "/health"
    }


@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["General"]
)
def health_check():
    """
    Confirm that the API server is running.

    This does not test GitHub or Gemini availability.
    """

    return {
        "status": "healthy",

        "service": "IssueFix AI",

        "version": "0.6.0"
    }


# Register all issue-analysis endpoints.
app.include_router(issue_router)
