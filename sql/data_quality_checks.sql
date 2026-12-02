-- these queries were used in pgadmin4

-- PART A: to check for orphaned keys
-- Addresses referencing customers that do not exist
SELECT
    'addresses.customer_id' AS relationship,
    COUNT(*) AS orphaned_records
FROM shop.addresses a
LEFT JOIN shop.customers c
    ON a.customer_id = c.customer_id
WHERE c.customer_id IS NULL

UNION ALL

-- Products referencing nonexistent categories
SELECT
    'products.category_id',
    COUNT(*)
FROM shop.products p
LEFT JOIN shop.categories c
    ON p.category_id = c.category_id
WHERE c.category_id IS NULL

UNION ALL

-- Orders referencing nonexistent customers
SELECT
    'orders.customer_id',
    COUNT(*)
FROM shop.orders o
LEFT JOIN shop.customers c
    ON o.customer_id = c.customer_id
WHERE c.customer_id IS NULL

UNION ALL

-- Orders referencing nonexistent shipping addresses
SELECT
    'orders.shipping_address_id',
    COUNT(*)
FROM shop.orders o
LEFT JOIN shop.addresses a
    ON o.shipping_address_id = a.address_id
WHERE o.shipping_address_id IS NOT NULL
  AND a.address_id IS NULL

UNION ALL

-- Order items referencing nonexistent orders
SELECT
    'order_items.order_id',
    COUNT(*)
FROM shop.order_items oi
LEFT JOIN shop.orders o
    ON oi.order_id = o.order_id
WHERE o.order_id IS NULL

UNION ALL

-- Order items referencing nonexistent products
SELECT
    'order_items.product_id',
    COUNT(*)
FROM shop.order_items oi
LEFT JOIN shop.products p
    ON oi.product_id = p.product_id
WHERE p.product_id IS NULL

UNION ALL

-- Payments referencing nonexistent orders
SELECT
    'payments.order_id',
    COUNT(*)
FROM shop.payments p
LEFT JOIN shop.orders o
    ON p.order_id = o.order_id
WHERE o.order_id IS NULL;

--- PART B: Check uniqueness of category names and product SKUs

SELECT
    category_name,
    COUNT(*) AS occurrences
FROM shop.categories
GROUP BY category_name
HAVING COUNT(*) > 1;

SELECT
    sku,
    COUNT(*) AS occurrences
FROM shop.products
GROUP BY sku
HAVING COUNT(*) > 1;

-- PART C: Examine payment Statuses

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