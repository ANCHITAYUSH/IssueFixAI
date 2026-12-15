
from sqlalchemy import inspect

from database.connection import (
    engine,
    check_database_connection
)


def test_database_connection():
    """
    Verify PostgreSQL connectivity.
    """

    assert check_database_connection() is True


def test_analysis_jobs_table():
    """
    Verify that the required database table
    exists after running Alembic migrations.
    """

    # Inspect the PostgreSQL database schema.
    inspector = inspect(engine)

    # Verify the table was created.
    assert inspector.has_table(
        "analysis_jobs"
    )


if __name__ == "__main__":

    # Execute connectivity checks manually.
    test_database_connection()

    print("PostgreSQL connection successful")

    test_analysis_jobs_table()

    print("analysis_jobs table exists")
