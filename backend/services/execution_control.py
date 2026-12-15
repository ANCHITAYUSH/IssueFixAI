
from threading import BoundedSemaphore

from config import MAX_JOB_WORKERS


# Shared execution limit for synchronous
# and background analysis requests.
analysis_slot = BoundedSemaphore(
    MAX_JOB_WORKERS
)
