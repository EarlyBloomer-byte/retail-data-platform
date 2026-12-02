
from sqlalchemy import text
from src.db import get_source_engine


# Foreign key relationships to validate
CHECKS = {
    "addresses.customer_id -> customers.customer_id": """
        SELECT COUNT(*)
        FROM shop.addresses a
        LEFT JOIN shop.customers c
            ON a.customer_id = c.customer_id
        WHERE c.customer_id IS NULL
    """,

    "products.category_id -> categories.category_id": """
        SELECT COUNT(*)
        FROM shop.products p
        LEFT JOIN shop.categories c
            ON p.category_id = c.category_id
        WHERE c.category_id IS NULL
    """,

    "orders.customer_id -> customers.customer_id": """
        SELECT COUNT(*)
        FROM shop.orders o
        LEFT JOIN shop.customers c
            ON o.customer_id = c.customer_id
        WHERE c.customer_id IS NULL
    """,

    "orders.shipping_address_id -> addresses.address_id": """
        SELECT COUNT(*)
        FROM shop.orders o
        LEFT JOIN shop.addresses a
            ON o.shipping_address_id = a.address_id
        WHERE o.shipping_address_id IS NOT NULL
          AND a.address_id IS NULL
    """,

    "order_items.order_id -> orders.order_id": """
        SELECT COUNT(*)
        FROM shop.order_items oi
        LEFT JOIN shop.orders o
            ON oi.order_id = o.order_id
        WHERE o.order_id IS NULL
    """,

    "order_items.product_id -> products.product_id": """
        SELECT COUNT(*)
        FROM shop.order_items oi
        LEFT JOIN shop.products p
            ON oi.product_id = p.product_id
        WHERE p.product_id IS NULL
    """,

    "payments.order_id -> orders.order_id": """
        SELECT COUNT(*)
        FROM shop.payments p
        LEFT JOIN shop.orders o
            ON p.order_id = o.order_id
        WHERE o.order_id IS NULL
    """
}


def check_relationships(connection):
    print("\nFOREIGN KEY / REFERENTIAL INTEGRITY CHECKS")
    print("=" * 65)

    for relationship, query in CHECKS.items():
        count = connection.execute(text(query)).scalar_one()

        status = "PASS" if count == 0 else "ISSUES FOUND"

        print(f"{relationship}")
        print(f"Orphaned records: {count} | {status}\n")


def check_uniqueness(connection):
    print("\nUNIQUENESS CHECKS")
    print("=" * 65)

    uniqueness_checks = {
        "Duplicate category names": """
            SELECT COUNT(*)
            FROM (
                SELECT category_name
                FROM shop.categories
                GROUP BY category_name
                HAVING COUNT(*) > 1
            ) duplicates
        """,

        "Duplicate product SKUs": """
            SELECT COUNT(*)
            FROM (
                SELECT sku
                FROM shop.products
                GROUP BY sku
                HAVING COUNT(*) > 1
            ) duplicates
        """
    }

    for description, query in uniqueness_checks.items():
        count = connection.execute(text(query)).scalar_one()

        status = "PASS" if count == 0 else "ISSUES FOUND"

        print(f"{description}: {count} | {status}")


def analyze_payments(connection):
    print("\nPAYMENT STATUS ANALYSIS")
    print("=" * 65)

    payment_query = text("""
        SELECT
            payment_status,
            COUNT(*) AS total_payments,
            COUNT(*) FILTER (
                WHERE paid_at IS NULL
            ) AS missing_paid_at,
            COUNT(*) FILTER (
                WHERE transaction_ref IS NULL
            ) AS missing_transaction_ref
        FROM shop.payments
        GROUP BY payment_status
        ORDER BY total_payments DESC;
    """)

    results = connection.execute(payment_query).fetchall()

    print(
        f"{'STATUS':<20}"
        f"{'TOTAL':<12}"
        f"{'NO PAID_AT':<15}"
        f"{'NO REFERENCE':<15}"
    )

    for row in results:
        print(
            f"{row.payment_status:<20}"
            f"{row.total_payments:<12}"
            f"{row.missing_paid_at:<15}"
            f"{row.missing_transaction_ref:<15}"
        )


def main():
    engine = get_source_engine()

    try:
        with engine.connect() as connection:

            check_relationships(connection)

            check_uniqueness(connection)

            analyze_payments(connection)

        print("\nAll data quality checks completed!")

    except Exception as error:
        print("\nData quality checks failed:", error)

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()