
from sqlalchemy import text

from src.db import get_source_engine, get_warehouse_engine
from src.loader import load_table


def get_record_count(engine, query):
    """Execute a count query and return its result."""

    with engine.connect() as connection:
        return connection.execute(text(query)).scalar_one()


def get_customer_watermark():
    """Retrieve the saved customer watermark."""

    engine = get_warehouse_engine()

    try:
        with engine.connect() as connection:
            return connection.execute(
                text("""
                    SELECT last_successful_updated_at
                    FROM staging.etl_watermarks
                    WHERE table_name = 'customers'
                """)
            ).scalar_one_or_none()

    finally:
        engine.dispose()


def main():
    source_engine = get_source_engine()
    warehouse_engine = get_warehouse_engine()

    try:
        print("\nTESTING INCREMENTAL LOADING")
        print("=" * 60)

        # Get the actual source record count.
        source_count = get_record_count(
            source_engine,
            "SELECT COUNT(*) FROM shop.customers"
        )

        print(f"Source customer records: {source_count}")

        # First load: no watermark exists, so all records are loaded.
        print("\nFIRST LOAD")

        first_load = load_table(
            "customers",
            chunk_size=100
        )

        first_count = get_record_count(
            warehouse_engine,
            "SELECT COUNT(*) FROM staging.customers"
        )

        first_watermark = get_customer_watermark()

        print(f"Rows processed: {first_load}")
        print(f"Rows in staging: {first_count}")
        print(f"Watermark: {first_watermark}")

        # Second load: the saved watermark is now used.
        print("\nSECOND LOAD")

        second_load = load_table(
            "customers",
            chunk_size=100
        )

        second_count = get_record_count(
            warehouse_engine,
            "SELECT COUNT(*) FROM staging.customers"
        )

        second_watermark = get_customer_watermark()

        print(f"Rows processed: {second_load}")
        print(f"Rows in staging: {second_count}")
        print(f"Watermark: {second_watermark}")

        # Validate the results.
        print("\nINCREMENTAL LOADING VALIDATION")
        print("-" * 60)

        checks = {
            "Source and staging counts match":
                source_count == first_count == second_count,

            "First load processed all customers":
                first_load == source_count,

            "Watermark was saved":
                first_watermark is not None,

            "Watermark did not move backwards":
                (
                    second_watermark is not None
                    and second_watermark >= first_watermark
                ),
        }

        for description, passed in checks.items():
            status = "PASS" if passed else "FAIL"
            print(f"{description}: {status}")

        if all(checks.values()):
            print("\nOVERALL RESULT: PASS")
        else:
            print("\nOVERALL RESULT: CHECK REQUIRED")

    except Exception as error:
        print("\nTEST FAILED:", error)

    finally:
        source_engine.dispose()
        warehouse_engine.dispose()


if __name__ == "__main__":
    main()
