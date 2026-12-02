from sqlalchemy import text
from src.db import get_source_engine

# Source tables and their primary keys
TABLES = {
    "categories": "category_id",
    "customers": "customer_id",
    "addresses": "address_id",
    "products": "product_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id",
}


def profile_source():
    engine = get_source_engine()

    try:
        with engine.connect() as connection:

            for table, primary_key in TABLES.items():

                print("\n" + "=" * 55)
                print(f"DATA QUALITY PROFILE: {table.upper()}")
                print("=" * 55)

                # Get column names
                columns = connection.execute(
                    text("""
                        SELECT column_name
                        FROM information_schema.columns
                        WHERE table_schema = 'shop'
                          AND table_name = :table
                        ORDER BY ordinal_position;
                    """),
                    {"table": table}
                ).scalars().all()

                # Count missing values in each column
                print("\nMissing values:")

                for column in columns:
                    quoted_table = (
                        connection.dialect.identifier_preparer.quote(table)
                    )
                    quoted_column = (
                        connection.dialect.identifier_preparer.quote(column)
                    )

                    query = text(
                        f"SELECT COUNT(*) FROM shop.{quoted_table} "
                        f"WHERE {quoted_column} IS NULL"
                    )

                    missing = connection.execute(query).scalar_one()

                    if missing > 0:
                        print(f"  {column}: {missing}")
                    else:
                        print(f"  {column}: 0")

                # Check duplicate primary keys
                quoted_table = (
                    connection.dialect.identifier_preparer.quote(table)
                )
                quoted_pk = (
                    connection.dialect.identifier_preparer.quote(primary_key)
                )

                duplicate_query = text(f"""
                    SELECT COUNT(*)
                    FROM (
                        SELECT {quoted_pk}
                        FROM shop.{quoted_table}
                        GROUP BY {quoted_pk}
                        HAVING COUNT(*) > 1
                    ) AS duplicates;
                """)

                duplicates = connection.execute(
                    duplicate_query
                ).scalar_one()

                print(f"\nDuplicate {primary_key} values: {duplicates}")

        print("\nData quality profiling completed!")

    except Exception as error:
        print("Profiling failed:", error)

    finally:
        engine.dispose()


if __name__ == "__main__":
    profile_source()
