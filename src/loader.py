from sqlalchemy import MetaData, Table, text, delete
from sqlalchemy.dialects.postgresql import insert as pg_insert

from src.db import get_source_engine, get_warehouse_engine


TABLES = {
    "categories": "category_id",
    "customers": "customer_id",
    "addresses": "address_id",
    "products": "product_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id",
}

FULL_LOAD_TABLES = {
    "categories",
    "products",
}


def load_table(table_name: str, chunk_size: int = 500) -> int:
    """
    Load source records into local staging.

    Categories and products use full refresh.
    Other tables use incremental loading based on updated_at.

    Future-dated records are loaded but cannot advance
    the incremental watermark.
    """

    if table_name not in TABLES:
        raise ValueError(f"Unsupported table: {table_name}")

    if chunk_size < 1:
        raise ValueError("chunk_size must be greater than zero")

    primary_key = TABLES[table_name]
    is_full_load = table_name in FULL_LOAD_TABLES

    source_engine = get_source_engine()
    warehouse_engine = get_warehouse_engine()

    rows_processed = 0
    new_watermark = None

    try:
        metadata = MetaData()

        target_table = Table(
            table_name,
            metadata,
            schema="staging",
            autoload_with=warehouse_engine
        )

        previous_watermark = None

        if not is_full_load:
            with warehouse_engine.connect() as connection:
                previous_watermark = connection.execute(
                    text("""
                        SELECT last_successful_updated_at
                        FROM staging.etl_watermarks
                        WHERE table_name = :table_name
                    """),
                    {"table_name": table_name}
                ).scalar_one_or_none()

        print(f"\nLoading table: {table_name}")

        if is_full_load:
            print("Strategy: FULL REFRESH")

        else:
            print("Strategy: INCREMENTAL")
            print(f"Previous watermark: {previous_watermark}")

        with source_engine.connect() as source_connection:

            # Use the source database clock as the time reference.
            source_current_time = source_connection.execute(
                text("SELECT CURRENT_TIMESTAMP")
            ).scalar_one()

            effective_watermark = previous_watermark

            if not is_full_load and (
                previous_watermark is not None
                and previous_watermark > source_current_time
            ):
                print(
                    "WARNING: Previous watermark is in the future. "
                    "Recalculating a safe watermark."
                )

                effective_watermark = source_connection.execute(
                    text(f"""
                        SELECT MAX(updated_at)
                        FROM shop."{table_name}"
                        WHERE updated_at <= CURRENT_TIMESTAMP
                    """)
                ).scalar_one_or_none()

                print(
                    f"Recalculated watermark: {effective_watermark}"
                )

            # Keep the last safe watermark if no newer eligible
            # records are found during this run.
            if not is_full_load:
                new_watermark = effective_watermark

            if is_full_load or effective_watermark is None:
                source_query = text(
                    f'SELECT * FROM shop."{table_name}" '
                    f'ORDER BY "{primary_key}"'
                )
                query_parameters = {}

            else:
                source_query = text(
                    f'SELECT * FROM shop."{table_name}" '
                    f'WHERE updated_at >= :watermark '
                    f'ORDER BY updated_at, "{primary_key}"'
                )
                query_parameters = {
                    "watermark": effective_watermark
                }

            result = source_connection.execution_options(
                stream_results=True
            ).execute(source_query, query_parameters)

            with warehouse_engine.begin() as warehouse_connection:

                if is_full_load:
                    warehouse_connection.execute(
                        delete(target_table)
                    )

                while True:
                    batch = result.mappings().fetchmany(chunk_size)

                    if not batch:
                        break

                    records = [dict(row) for row in batch]

                    if not is_full_load:

                        # Only timestamps at or before the source
                        # database clock can advance the watermark.
                        eligible_timestamps = [
                            record["updated_at"]
                            for record in records
                            if record["updated_at"] <= source_current_time
                        ]

                        if eligible_timestamps:
                            batch_watermark = max(
                                eligible_timestamps
                            )

                            if (
                                new_watermark is None
                                or batch_watermark > new_watermark
                            ):
                                new_watermark = batch_watermark

                    insert_statement = pg_insert(
                        target_table
                    ).values(records)

                    update_columns = {
                        column.name: insert_statement.excluded[column.name]
                        for column in target_table.columns
                        if column.name != primary_key
                    }

                    upsert_statement = (
                        insert_statement.on_conflict_do_update(
                            index_elements=[primary_key],
                            set_=update_columns
                        )
                    )

                    warehouse_connection.execute(upsert_statement)

                    rows_processed += len(records)

                # Save only the safe watermark after successful loading.
                if not is_full_load and new_watermark is not None:

                    warehouse_connection.execute(
                        text("""
                            INSERT INTO staging.etl_watermarks (
                                table_name,
                                last_successful_updated_at,
                                last_successful_run_at
                            )
                            VALUES (
                                :table_name,
                                :watermark,
                                NOW()
                            )
                            ON CONFLICT (table_name)
                            DO UPDATE SET
                                last_successful_updated_at =
                                    EXCLUDED.last_successful_updated_at,
                                last_successful_run_at = NOW()
                        """),
                        {
                            "table_name": table_name,
                            "watermark": new_watermark
                        }
                    )

        print(f"Rows processed: {rows_processed}")

        if not is_full_load:
            print(f"New safe watermark: {new_watermark}")
            print(f"Source database time: {source_current_time}")

        print(f"{table_name}: LOAD SUCCESSFUL")

        return rows_processed

    except Exception as error:
        print(f"Loading failed for {table_name}: {error}")
        raise

    finally:
        source_engine.dispose()
        warehouse_engine.dispose()


if __name__ == "__main__":
    print("Table loader module is ready.")
