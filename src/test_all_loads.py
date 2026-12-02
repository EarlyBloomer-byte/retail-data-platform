
from sqlalchemy import text

from src.db import get_source_engine, get_warehouse_engine
from src.loader import load_table, TABLES, FULL_LOAD_TABLES


def get_count(engine, schema, table_name):
    """Return the number of records in a table."""

    query = text(
        f'SELECT COUNT(*) FROM "{schema}"."{table_name}"'
    )

    with engine.connect() as connection:
        return connection.execute(query).scalar_one()


def get_duplicate_count(engine, table_name, primary_key):
    """Count duplicate primary-key values in a staging table."""

    query = text(f"""
        SELECT COUNT(*)
        FROM (
            SELECT "{primary_key}"
            FROM staging."{table_name}"
            GROUP BY "{primary_key}"
            HAVING COUNT(*) > 1
        ) AS duplicates
    """)

    with engine.connect() as connection:
        return connection.execute(query).scalar_one()


def check_watermark(engine, table_name):
    """Check whether an incremental table has a saved watermark."""

    query = text("""
        SELECT last_successful_updated_at
        FROM staging.etl_watermarks
        WHERE table_name = :table_name
    """)

    with engine.connect() as connection:
        return connection.execute(
            query,
            {"table_name": table_name}
        ).scalar_one_or_none()


def main():
    source_engine = get_source_engine()
    warehouse_engine = get_warehouse_engine()

    results = []

    # Load parent tables before dependent tables.
    table_order = [
        "categories",
        "customers",
        "addresses",
        "products",
        "orders",
        "order_items",
        "payments",
    ]

    try:
        print("\nCOMPLETE DATA LOADING TEST")
        print("=" * 75)

        for table_name in table_order:
            primary_key = TABLES[table_name]

            print(f"\n{'-' * 60}")
            print(f"TABLE: {table_name}")

            # Run the appropriate loading strategy.
            processed = load_table(table_name, chunk_size=500)

            # Compare source and warehouse record counts.
            source_count = get_count(
                source_engine,
                "shop",
                table_name
            )

            staging_count = get_count(
                warehouse_engine,
                "staging",
                table_name
            )

            duplicate_count = get_duplicate_count(
                warehouse_engine,
                table_name,
                primary_key
            )

            # Incremental tables must have a saved watermark.
            watermark_ok = True

            if table_name not in FULL_LOAD_TABLES:
                watermark_ok = (
                    check_watermark(
                        warehouse_engine,
                        table_name
                    ) is not None
                )

            count_ok = source_count == staging_count
            duplicates_ok = duplicate_count == 0

            passed = (
                count_ok
                and duplicates_ok
                and watermark_ok
            )

            results.append({
                "table": table_name,
                "source": source_count,
                "staging": staging_count,
                "processed": processed,
                "duplicates": duplicate_count,
                "watermark": watermark_ok,
                "passed": passed,
            })

            print(f"Source records:       {source_count}")
            print(f"Staging records:      {staging_count}")
            print(f"Rows processed:       {processed}")
            print(f"Duplicate PK groups: {duplicate_count}")

            if table_name not in FULL_LOAD_TABLES:
                print(f"Watermark saved:      {watermark_ok}")

            print(
                "RESULT: "
                + ("PASS" if passed else "FAIL")
            )

        # Final summary.
        print("\n")
        print("=" * 75)
        print("FINAL VALIDATION SUMMARY")
        print("=" * 75)

        print(
            f"{'TABLE':<18}"
            f"{'SOURCE':>10}"
            f"{'STAGING':>10}"
            f"{'PROCESSED':>12}"
            f"{'RESULT':>12}"
        )

        for result in results:
            print(
                f"{result['table']:<18}"
                f"{result['source']:>10}"
                f"{result['staging']:>10}"
                f"{result['processed']:>12}"
                f"{'PASS' if result['passed'] else 'FAIL':>12}"
            )

        successful = sum(
            result["passed"] for result in results
        )

        print("\n")
        print(f"Tables passed: {successful}/{len(results)}")

        if successful == len(results):
            print("OVERALL RESULT: ALL TABLES PASSED")
        else:
            print("OVERALL RESULT: SOME CHECKS FAILED")

    except Exception as error:
        print("\nTEST FAILED:", error)
        raise

    finally:
        source_engine.dispose()
        warehouse_engine.dispose()


if __name__ == "__main__":
    main()
