import os

from pathlib import Path
from dotenv import load_dotenv


# Get the absolute path of the backend directory.
# This allows us to locate .env regardless of the
# directory from which the application is executed.
BASE_DIR = Path(__file__).resolve().parent


# Load environment variables from the .env file.
load_dotenv(BASE_DIR / ".env")


# Gemini API credentials.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")


# GitHub token is optional for public repositories.
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")


# Maximum number of file paths sent to Gemini
# during the file selection stage.
MAX_CANDIDATE_FILES = 100


# Maximum number of source files that Gemini
# can select for code analysis.
MAX_SELECTED_FILES = 5


# Maximum allowed size of an individual file in bytes.
# This prevents downloading very large source files.
MAX_FILE_SIZE = 30_000


# Maximum combined source-code characters sent
# during the final code generation stage.
MAX_CONTEXT_CHARS = 60_000


# Limit issue descriptions and comments to prevent
# unnecessarily large prompts.
MAX_ISSUE_CHARS = 12_000
MAX_COMMENT_CHARS = 8_000

# -----------------------------------------
# Semantic retrieval configuration
# -----------------------------------------

# Local sentence embedding model.
EMBEDDING_MODEL = (
    "sentence-transformers/all-MiniLM-L6-v2"
)

# Run the embedding model on CPU.
EMBEDDING_DEVICE = "cpu"

# Maximum files downloaded for indexing.
# This protects our prototype from making
# thousands of GitHub API requests.
MAX_INDEX_FILES = 100

# Maximum combined source characters to index.
MAX_INDEX_CHARS = 500_000

# Maximum approximate tokens in each chunk.
# MiniLM has a relatively small input limit,
# so we will use its tokenizer for chunking.
CHUNK_TOKENS = 180

# Number of overlapping tokens between chunks.
CHUNK_OVERLAP = 30

# Number of files returned by each retriever.
RETRIEVAL_TOP_K = 20

# Number of hybrid-ranked files sent to Gemini.
HYBRID_TOP_K = 20

# Reciprocal Rank Fusion constant.
RRF_K = 60

# -----------------------------------------
# Structured fix configuration
# -----------------------------------------

# Maximum number of files that Gemini
# is allowed to modify in one response.
MAX_FIX_FILES = 5

# Maximum output tokens for fix generation.
# This is higher than file selection because
# Gemini must return complete corrected files.
MAX_FIX_OUTPUT_TOKENS = 8192

# Number of unchanged lines displayed
# around each modification in the Git diff.
DIFF_CONTEXT_LINES = 3

# Directory where generated fixes are saved.
# BASE_DIR points to the backend directory.
OUTPUT_DIR = BASE_DIR.parent / "outputs"

# -----------------------------------------
# Agent configuration
# -----------------------------------------

# Maximum number of LLM requests allowed
# during repository investigation.
MAX_AGENT_ROUNDS = 5

# Maximum number of tool executions allowed
# during a single investigation.
MAX_AGENT_TOOL_CALLS = 8

# Maximum number of matching paths returned
# by a repository search operation.
MAX_TOOL_SEARCH_RESULTS = 10

# Maximum output tokens for each agent response.
MAX_AGENT_OUTPUT_TOKENS = 2048

# ==========================================
# BACKGROUND JOB CONFIGURATION
# ==========================================

# Maximum number of simultaneous AI analyses.
MAX_JOB_WORKERS = 1

# Maximum number of additional waiting jobs.
MAX_QUEUED_JOBS = 5

# Maximum number of jobs retained in memory.
MAX_STORED_JOBS = 100

# Time between SSE status checks, in seconds.
SSE_POLL_INTERVAL = 0.5

# Keep idle SSE connections alive.
SSE_HEARTBEAT_SECONDS = 15


# ==========================================
# LLM RELIABILITY
# ==========================================

# Gemini HTTP timeout in milliseconds.
GEMINI_TIMEOUT_MS = 60000

# Total attempts per model, including
# the original request.
GEMINI_RETRY_ATTEMPTS = 3

# ==========================================
# DATABASE CONFIGURATION
# ==========================================

# Read the database connection string.
DATABASE_URL = os.getenv("DATABASE_URL", "")

# Number of connections retained in the pool.
DATABASE_POOL_SIZE = 5

# Maximum temporary connections beyond
# the configured pool size.
DATABASE_MAX_OVERFLOW = 5

# Maximum time to wait for a pooled connection.
DATABASE_POOL_TIMEOUT = 30

# Recycle older database connections.
DATABASE_POOL_RECYCLE = 1800

# Default number of history records per page.
HISTORY_DEFAULT_PAGE_SIZE = 20

# Maximum allowed records per history request.
HISTORY_MAX_PAGE_SIZE = 100


# Fail immediately if required configuration is missing.
# This is preferable to discovering the problem later
# during an API request.
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY is missing")


if not GEMINI_MODEL:
    raise ValueError("GEMINI_MODEL is missing")
