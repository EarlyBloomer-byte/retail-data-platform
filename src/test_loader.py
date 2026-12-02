
from sqlalchemy import text

from src.db import get_warehouse_engine
from src.loader import load_table


def get_staging_count():
    """Return the number of records in staging.categories."""

    engine = get_warehouse_engine()

    try:
        with engine.connect() as connection:
            count = connection.execute(
                text("SELECT COUNT(*) FROM staging.categories")
            ).scalar_one()

            return count

    finally:
        engine.dispose()


def main():
    print("\nTESTING LOADER IDEMPOTENCY")
    print("=" * 55)

    try:
        # First load
        print("\nFIRST LOAD")
        first_load = load_table("categories", chunk_size=5)
        first_count = get_staging_count()

        print(f"Rows processed: {first_load}")
        print(f"Rows in staging: {first_count}")

        # Second load
        print("\nSECOND LOAD")
        second_load = load_table("categories", chunk_size=5)
        second_count = get_staging_count()

        print(f"Rows processed: {second_load}")
        print(f"Rows in staging: {second_count}")

        # Compare the results
        print("\nIDEMPOTENCY VALIDATION")
        print("-" * 55)

        if (
            first_count == 8
            and second_count == 8
            and first_load == 8
            and second_load == 8
        ):
            print("RESULT: PASS")
            print("Repeated loads did not create duplicate records.")
        else:
            print("RESULT: CHECK REQUIRED")
            print("The expected record counts were not obtained.")

    except Exception as error:
        print("\nTEST FAILED:", error)


if __name__ == "__main__":
    main()
