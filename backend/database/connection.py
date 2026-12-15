
from contextlib import contextmanager

from sqlalchemy import create_engine, text

from sqlalchemy.orm import (
    DeclarativeBase,
    sessionmaker
)

from config import (
    DATABASE_URL,
    DATABASE_POOL_SIZE,
    DATABASE_MAX_OVERFLOW,
    DATABASE_POOL_TIMEOUT,
    DATABASE_POOL_RECYCLE
)


# Validate database configuration.
if not DATABASE_URL:

    raise RuntimeError(
        "DATABASE_URL is missing from .env"
    )


# ==========================================
# DATABASE ENGINE
# ==========================================

# The engine manages database connectivity
# and the connection pool.
engine = create_engine(

    DATABASE_URL,

    # Check connections before using them.
    pool_pre_ping=True,

    # Number of persistent pooled connections.
    pool_size=DATABASE_POOL_SIZE,

    # Additional temporary connections.
    max_overflow=DATABASE_MAX_OVERFLOW,

    # Maximum wait for a pooled connection.
    pool_timeout=DATABASE_POOL_TIMEOUT,

    # Recycle old connections.
    pool_recycle=DATABASE_POOL_RECYCLE,

    # Avoid printing SQL queries by default.
    echo=False,

    # Avoid including bound parameters in
    # SQLAlchemy error messages.
    hide_parameters=True,

    # PostgreSQL connection and query timeouts.
    connect_args={
        "connect_timeout": 10,
        "options": "-c statement_timeout=30000"
    }
)


# ==========================================
# SESSION FACTORY
# ==========================================

# Create independent database sessions.
SessionLocal = sessionmaker(

    bind=engine,

    autoflush=False,

    expire_on_commit=False
)


# ==========================================
# ORM BASE CLASS
# ==========================================

class Base(DeclarativeBase):
    """
    All SQLAlchemy ORM models inherit
    from this base class.
    """

    pass


# ==========================================
# DATABASE SESSION MANAGEMENT
# ==========================================

@contextmanager
def database_session():
    """
    Create a database session for one operation.

    Commit successful operations, roll back failed
    operations and always close the session.
    """

    # Create a new session.
    session = SessionLocal()

    try:

        # Allow the caller to use the session.
        yield session

        # Save successful changes.
        session.commit()

    except Exception:

        # Undo uncommitted changes.
        session.rollback()

        # Propagate the original error.
        raise

    finally:

        # Release database resources.
        session.close()


def check_database_connection():
    """
    Verify that PostgreSQL is reachable.
    """

    with engine.connect() as connection:

        # Execute a lightweight SQL query.
        result = connection.execute(
            text("SELECT 1")
        )

        return result.scalar_one() == 1
