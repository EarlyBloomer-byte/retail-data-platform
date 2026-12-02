from sqlalchemy import text

from src.db import get_source_engine


def main():
    engine = get_source_engine()

    try:
        query = text("""
            SELECT
                order_item_id,
                order_id,
                product_id,
                quantity,
                created_at,
                updated_at,
                updated_at - CURRENT_TIMESTAMP AS time_ahead
            FROM shop.order_items
            WHERE updated_at > CURRENT_TIMESTAMP
            ORDER BY updated_at DESC
        """)

        with engine.connect() as connection:

            records = connection.execute(query).mappings().all()

            print("\nFUTURE-DATED ORDER ITEMS")
            print("=" * 100)
            print(f"Records found: {len(records)}")

            for record in records:
                print("-" * 100)
                print(f"Order item ID: {record['order_item_id']}")
                print(f"Order ID:      {record['order_id']}")
                print(f"Product ID:    {record['product_id']}")
                print(f"Quantity:      {record['quantity']}")
                print(f"Created at:    {record['created_at']}")
                print(f"Updated at:    {record['updated_at']}")
                print(f"Time ahead:    {record['time_ahead']}")

            print("\nINSPECTION COMPLETE")

    except Exception as error:
        print("\nINSPECTION FAILED:", error)
        raise

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
