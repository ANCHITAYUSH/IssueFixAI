
from logging.config import fileConfig

from alembic import context

from database.connection import Base, engine

# Import ORM models so their table definitions
# are registered in Base.metadata.
from database import models


# Retrieve the Alembic configuration.
config = context.config


# Configure migration logging.
if config.config_file_name is not None:

    fileConfig(
        config.config_file_name
    )


# Provide SQLAlchemy table metadata.
target_metadata = Base.metadata


def run_migrations_offline():
    """
    Generate migration SQL without connecting
    to the database.
    """

    context.configure(

        dialect_name="postgresql",

        target_metadata=target_metadata,

        literal_binds=True,

        dialect_opts={
            "paramstyle": "named"
        },

        compare_type=True
    )

    # Execute migrations in offline mode.
    with context.begin_transaction():

        context.run_migrations()


def run_migrations_online():
    """
    Connect to PostgreSQL and execute migrations.
    """

    # Reuse the configured SQLAlchemy engine.
    with engine.connect() as connection:

        context.configure(

            connection=connection,

            target_metadata=target_metadata,

            # Detect column type changes.
            compare_type=True
        )

        # Execute migration operations
        # inside a transaction.
        with context.begin_transaction():

            context.run_migrations()


# Select the migration execution mode.
if context.is_offline_mode():

    run_migrations_offline()

else:

    run_migrations_online()
