from sqlalchemy import text
from src.db import get_source_engine


def test_source_connection():
    engine = get_source_engine()

    try:
        with engine.connect() as connection:

            # Confirm which database we connected to
            database = connection.execute(
                text("SELECT current_database();")
            ).scalar_one()

            print("Supabase connection successful!")
            print("Database:", database)

            # Inspect tables in the shop schema
            tables = connection.execute(
                text("""
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = :schema
                      AND table_type = 'BASE TABLE'
                    ORDER BY table_name;
                """),
                {"schema": "shop"}
            ).scalars().all()

            print("\nTables found in shop schema:")

            for table in tables:
                print(f"- {table}")

            # Test access to the customers table
            customer_count = connection.execute(
                text("SELECT COUNT(*) FROM shop.customers;")
            ).scalar_one()

            print("\nCustomer records:", customer_count)

    except Exception as error:
        print("\nSource connection failed.")
        print("Error:", error)

    finally:
        engine.dispose()


if __name__ == "__main__":
    test_source_connection()
