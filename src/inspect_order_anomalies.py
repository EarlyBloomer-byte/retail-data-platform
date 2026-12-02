from sqlalchemy import text

from src.db import get_source_engine


def main():
    engine = get_source_engine()

    try:
        with engine.connect() as connection:

            print("\n1. FUTURE-DATED ORDER ITEMS AND THEIR ORDERS")
            print("=" * 90)

            future_query = text("""
                SELECT
                    oi.order_item_id,
                    oi.order_id,
                    oi.quantity,
                    oi.created_at AS item_created_at,
                    o.order_date,
                    o.created_at AS order_created_at,
                    o.status AS order_status
                FROM shop.order_items oi
                JOIN shop.orders o
                    ON oi.order_id = o.order_id
                WHERE oi.updated_at > CURRENT_TIMESTAMP
                ORDER BY oi.order_id, oi.order_item_id
            """)

            future_records = connection.execute(
                future_query
            ).mappings().all()

            for row in future_records:
                print(dict(row))

            print("\n2. NON-POSITIVE ORDER ITEM QUANTITIES")
            print("=" * 90)

            quantity_query = text("""
                SELECT
                    order_item_id,
                    order_id,
                    product_id,
                    quantity,
                    unit_price,
                    discount_pct
                FROM shop.order_items
                WHERE quantity <= 0
                ORDER BY order_item_id
            """)

            invalid_records = connection.execute(
                quantity_query
            ).mappings().all()

            print(
                f"Records with quantity <= 0: "
                f"{len(invalid_records)}"
            )

            for row in invalid_records:
                print(dict(row))

            print("\n3. OVERALL QUANTITY VALIDATION")
            print("=" * 90)

            summary_query = text("""
                SELECT
                    COUNT(*) AS total_rows,
                    COUNT(*) FILTER (
                        WHERE quantity = 0
                    ) AS zero_quantities,
                    COUNT(*) FILTER (
                        WHERE quantity < 0
                    ) AS negative_quantities,
                    MIN(quantity) AS minimum_quantity,
                    MAX(quantity) AS maximum_quantity
                FROM shop.order_items
            """)

            summary = connection.execute(
                summary_query
            ).mappings().one()

            for key, value in summary.items():
                print(f"{key}: {value}")

            print("\nANOMALY INSPECTION COMPLETE")

    except Exception as error:
        print("\nINSPECTION FAILED:", error)
        raise

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
