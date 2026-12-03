from unittest.mock import patch

from sqlalchemy import text

from src.db import get_warehouse_engine
from src.loader import load_table as original_load_table
from src.pipeline import run_pipeline


def controlled_failure(table_name, chunk_size=500):
    """
    Allow categories to load normally, then simulate
    a failure when the pipeline reaches customers.
    """

    if table_name == "customers":
        raise RuntimeError(
            "Intentional failure for pipeline recovery testing."
        )

    return original_load_table(
        table_name,
        chunk_size=chunk_size
    )


def verify_failed_run():
    """Check that the pipeline recorded the simulated failure."""

    engine = get_warehouse_engine()

    query = text("""
        SELECT
            run_id,
            status,
            rows_extracted,
            rows_loaded,
            error_message
        FROM staging.pipeline_runs
        ORDER BY run_id DESC
        LIMIT 1
    """)

    try:
        with engine.connect() as connection:
            result = connection.execute(query).mappings().one()

        print("\nLATEST PIPELINE RUN")
        print("=" * 55)
        print(f"Run ID:          {result['run_id']}")
        print(f"Status:           {result['status']}")
        print(f"Rows extracted:   {result['rows_extracted']}")
        print(f"Rows loaded:      {result['rows_loaded']}")
        print(f"Error message:    {result['error_message']}")

        if result["status"] != "failed":
            raise AssertionError(
                "Expected pipeline status to be 'failed'."
            )

        if result["rows_loaded"] != 8:
            raise AssertionError(
                "Expected 8 rows to be recorded before failure."
            )

        print("\nFAILURE RECORDING TEST: PASS")

    finally:
        engine.dispose()


def main():
    print("=" * 65)
    print("PIPELINE FAILURE AND RECOVERY TEST")
    print("=" * 65)

    print("\nSimulating a failure on the customers table...")

    try:
        with patch(
            "src.pipeline.load_table",
            side_effect=controlled_failure
        ):
            run_pipeline()

    except RuntimeError as error:
        print(f"\nExpected failure captured: {error}")

    else:
        raise AssertionError(
            "The pipeline did not produce the expected failure."
        )

    verify_failed_run()


if __name__ == "__main__":
    main()
