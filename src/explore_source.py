from sqlalchemy import text
from src.db import get_source_engine

TABLES = [
    "categories",
    "customers",
    "addresses",
    "products",
    "orders",
    "order_items",
    "payments"
]


def explore_source():
    engine = get_source_engine()

    try:
        with engine.connect() as connection:

            print("=" * 55)
            print("SOURCE DATABASE EXPLORATION")
            print("=" * 55)

            for table in TABLES:

                # 1. Count records
                count = connection.execute(
                    text(f'SELECT COUNT(*) FROM shop."{table}"')
                ).scalar_one()

                print(f"\nTABLE: {table}")
                print(f"Total records: {count}")

                # 2. Inspect columns
                columns = connection.execute(
                    text("""
                        SELECT
                            column_name,
                            data_type,
                            is_nullable
                        FROM information_schema.columns
                        WHERE table_schema = 'shop'
                          AND table_name = :table
                        ORDER BY ordinal_position;
                    """),
                    {"table": table}
                ).fetchall()

                print("\nColumns:")

                for column in columns:
                    print(
                        f"  {column.column_name} | "
                        f"{column.data_type} | "
                        f"Nullable: {column.is_nullable}"
                    )

            print("\nExploration completed!")

    except Exception as error:
        print("Exploration failed:", error)

    finally:
        engine.dispose()


if __name__ == "__main__":
    explore_source()
