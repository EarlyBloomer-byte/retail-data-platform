{{
    config(
        materialized='table'
    )
}}

SELECT
    oi.order_item_id,
    oi.order_id,

    o.customer_id,
    oi.product_id,
    p.category_id,

    o.order_date,
    o.status AS order_status,

    oi.quantity,
    oi.unit_price,
    COALESCE(oi.discount_pct, 0) AS discount_pct,

    oi.quantity * oi.unit_price
        AS gross_amount,

    oi.quantity * oi.unit_price
        * COALESCE(oi.discount_pct, 0) / 100.0
        AS discount_amount,

    oi.quantity * oi.unit_price
        * (1 - COALESCE(oi.discount_pct, 0) / 100.0)
        AS net_amount,

    CASE
        WHEN oi.quantity > 0 THEN TRUE
        ELSE FALSE
    END AS is_valid_quantity,

    oi.created_at,
    oi.updated_at

FROM {{ ref('stg_order_items') }} AS oi

INNER JOIN {{ ref('stg_orders') }} AS o
    ON oi.order_id = o.order_id

INNER JOIN {{ ref('stg_products') }} AS p
    ON oi.product_id = p.product_id
