from sqlalchemy import text

from src.db import get_warehouse_engine
from src.loader import load_table
from src.logger import get_logger


TABLE_ORDER = [
    "categories",
    "customers",
    "addresses",
    "products",
    "orders",
    "order_items",
    "payments",
]

PIPELINE_NAME = "online_retail_ingestion"

logger = get_logger()


def create_pipeline_run(engine):
    """Create a new pipeline execution record."""

    query = text("""
        INSERT INTO staging.pipeline_runs (
            pipeline_name,
            status
        )
        VALUES (
            :pipeline_name,
            'running'
        )
        RETURNING run_id
    """)

    with engine.begin() as connection:
        run_id = connection.execute(
            query,
            {"pipeline_name": PIPELINE_NAME}
        ).scalar_one()

    return run_id


def update_pipeline_run(
    engine,
    run_id,
    status,
    rows_processed,
    error_message=None
):
    """Update pipeline execution metadata."""

    query = text("""
        UPDATE staging.pipeline_runs
        SET
            completed_at = NOW(),
            status = :status,
            rows_extracted = :rows_extracted,
            rows_loaded = :rows_loaded,
            error_message = :error_message
        WHERE run_id = :run_id
    """)

    with engine.begin() as connection:
        connection.execute(
            query,
            {
                "run_id": run_id,
                "status": status,
                "rows_extracted": rows_processed,
                "rows_loaded": rows_processed,
                "error_message": error_message,
            }
        )


def run_pipeline():
    """Execute the complete retail ingestion pipeline."""

    warehouse_engine = get_warehouse_engine()

    run_id = None
    total_rows_processed = 0

    logger.info("=" * 65)
    logger.info("ONLINE RETAIL DATA INGESTION PIPELINE STARTED")
    logger.info("Pipeline name: %s", PIPELINE_NAME)

    try:
        # Step 1: Register pipeline execution.
        run_id = create_pipeline_run(warehouse_engine)

        logger.info("Pipeline run ID: %s", run_id)

        # Step 2: Process all seven tables.
        for table_name in TABLE_ORDER:

            logger.info("Starting table: %s", table_name)

            rows_processed = load_table(
                table_name,
                chunk_size=500
            )

            total_rows_processed += rows_processed

            logger.info(
                "Completed table: %s | Rows processed: %s",
                table_name,
                rows_processed
            )

        # Step 3: Record successful execution.
        update_pipeline_run(
            engine=warehouse_engine,
            run_id=run_id,
            status="success",
            rows_processed=total_rows_processed
        )

        logger.info("Pipeline execution completed successfully.")
        logger.info("Total rows processed: %s", total_rows_processed)
        logger.info("Run ID: %s", run_id)
        logger.info("=" * 65)

    except Exception as error:

        logger.exception("PIPELINE EXECUTION FAILED")

        if run_id is not None:
            try:
                update_pipeline_run(
                    engine=warehouse_engine,
                    run_id=run_id,
                    status="failed",
                    rows_processed=total_rows_processed,
                    error_message=str(error)[:4000]
                )

                logger.info(
                    "Failed execution recorded. Run ID: %s",
                    run_id
                )

            except Exception:
                logger.exception(
                    "Could not update pipeline failure metadata."
                )

        raise

    finally:
        warehouse_engine.dispose()
        logger.info("Warehouse database connection disposed.")


if __name__ == "__main__":
    run_pipeline()
