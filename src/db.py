
import time

from sqlalchemy import create_engine, URL, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from src.config import SOURCE_DB, WAREHOUSE_DB
from src.logger import get_logger


logger = get_logger()

MAX_RETRIES = 3
RETRY_DELAYS = [2, 4]


def create_database_engine(
    config: dict,
    require_ssl: bool = False
) -> Engine:
    """Create and test a database engine with connection retries."""

    required_fields = [
        "host",
        "port",
        "database",
        "username",
        "password"
    ]

    missing = [
        field for field in required_fields
        if not config.get(field)
    ]

    if missing:
        raise ValueError(
            f"Missing database configuration: {missing}"
        )

    connection_url = URL.create(
        drivername="postgresql+psycopg2",
        username=config["username"],
        password=config["password"],
        host=config["host"],
        port=int(config["port"]),
        database=config["database"],
        query={"sslmode": "require"} if require_ssl else {}
    )

    engine = create_engine(
        connection_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 15}
    )

    # Attempt to establish a real database connection.
    for attempt in range(1, MAX_RETRIES + 1):

        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))

            logger.info(
                "Database connection successful on attempt %s/%s.",
                attempt,
                MAX_RETRIES
            )

            return engine

        except SQLAlchemyError:

            logger.exception(
                "Database connection attempt %s/%s failed.",
                attempt,
                MAX_RETRIES
            )

            engine.dispose()

            if attempt < MAX_RETRIES:
                delay = RETRY_DELAYS[attempt - 1]

                logger.warning(
                    "Retrying database connection in %s seconds.",
                    delay
                )

                time.sleep(delay)

    logger.error(
        "Database connection failed after %s attempts.",
        MAX_RETRIES
    )

    raise ConnectionError(
        f"Could not connect to database after {MAX_RETRIES} attempts."
    )


def get_source_engine():
    """Return a tested connection to the Supabase source database."""

    return create_database_engine(
        SOURCE_DB,
        require_ssl=True
    )


def get_warehouse_engine():
    """Return a tested connection to the local warehouse."""

    return create_database_engine(
        WAREHOUSE_DB
    )
