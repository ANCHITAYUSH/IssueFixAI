
from fastapi import (
    APIRouter,
    Request,
    Query
)

from api.job_schemas import (
    JobResponse,
    HistoryResponse
)

from jobs.job_models import JobStatus

from config import (
    HISTORY_DEFAULT_PAGE_SIZE,
    HISTORY_MAX_PAGE_SIZE
)

from exceptions.error_mapper import map_exception


# Create the analysis history router.
router = APIRouter(

    prefix="/api/v1/history",

    tags=["Analysis History"]
)


@router.get(
    "",
    response_model=HistoryResponse
)
def get_history(

    request: Request,

    # Validate the requested page number.
    page: int = Query(

        default=1,

        ge=1
    ),

    # Validate the requested page size.
    page_size: int = Query(

        default=HISTORY_DEFAULT_PAGE_SIZE,

        ge=1,

        le=HISTORY_MAX_PAGE_SIZE
    ),

    # Optional job status filter.
    status: JobStatus | None = Query(

        default=None
    ),

    # Optional repository URL or job ID search.
    search: str | None = Query(

        default=None,

        max_length=200
    )
):
    """
    Retrieve paginated analysis history
    from PostgreSQL.
    """

    # Reuse the application's job store.
    store = request.app.state.job_manager.store

    try:

        # Retrieve matching database records.
        history = store.get_history(

            page=page,

            page_size=page_size,

            status=status,

            search=search
        )

        # Convert internal job objects into
        # public API response objects.
        return HistoryResponse(

            items=[

                JobResponse.from_job(job)

                for job in history["items"]
            ],

            total=history["total"],

            page=history["page"],

            page_size=history["page_size"],

            total_pages=history["total_pages"]
        )

    except Exception as error:

        # Translate database errors into
        # standardized application exceptions.
        mapped = map_exception(error)

        # Avoid self-referencing exception chains.
        if mapped is error:

            raise

        raise mapped from error
