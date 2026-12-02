from sqlalchemy import create_engine, URL
from sqlalchemy.engine import Engine

from src.config import SOURCE_DB, WAREHOUSE_DB


def create_database_engine(
    config: dict,
    require_ssl: bool = False
) -> Engine:

    required_fields = [
        "host", "port", "database", "username", "password"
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

    return create_engine(
        connection_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 15}
    )


def get_source_engine():
    return create_database_engine(SOURCE_DB, require_ssl=True)


def get_warehouse_engine():
    return create_database_engine(WAREHOUSE_DB)
