from sqlalchemy import text

from src.db import get_source_engine


TABLES = [
    "categories",
    "customers",
    "addresses",
    "products",
    "orders",
    "order_items",
    "payments",
]


def main():
    engine = get_source_engine()

    try:
        print("\nSOURCE TIMESTAMP AUDIT")
        print("=" * 90)

        with engine.connect() as connection:

            # Get the source database's current time.
            database_time = connection.execute(
                text("SELECT CURRENT_TIMESTAMP")
            ).scalar_one()

            print(f"Source database time: {database_time}")
            print("-" * 90)

            print(
                f"{'TABLE':<18}"
                f"{'MAX UPDATED_AT':<38}"
                f"{'FUTURE ROWS':>14}"
                f"{'STATUS':>12}"
            )

            for table_name in TABLES:

                query = text(f"""
                    SELECT
                        MAX(updated_at) AS max_updated_at,
                        COUNT(*) FILTER (
                            WHERE updated_at > CURRENT_TIMESTAMP
                        ) AS future_rows
                    FROM shop."{table_name}"
                """)

                result = connection.execute(query).mappings().one()

                max_updated_at = result["max_updated_at"]
                future_rows = result["future_rows"]

                status = "CHECK" if future_rows > 0 else "OK"

                print(
                    f"{table_name:<18}"
                    f"{str(max_updated_at):<38}"
                    f"{future_rows:>14}"
                    f"{status:>12}"
                )

        print("\nAUDIT COMPLETE")

    except Exception as error:
        print("\nTIMESTAMP AUDIT FAILED:", error)
        raise

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
