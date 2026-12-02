from sqlalchemy import text
from src.db import get_warehouse_engine


def test_warehouse_connection():
    engine = get_warehouse_engine()

    try:
        with engine.connect() as connection:

            result = connection.execute(
                text("SELECT current_database(), version();")
            )

            database, version = result.fetchone()

            print("Connection successful!")
            print("Database:", database)
            print("PostgreSQL:", version)

    except Exception as error:
        print("Connection failed:", error)

    finally:
        engine.dispose()


if __name__ == "__main__":
    test_warehouse_connection()
