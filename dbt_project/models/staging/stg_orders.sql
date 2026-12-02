{{
    config(
        materialized='view'
    )
}}

SELECT
    order_id,
    customer_id,
    shipping_address_id,

    order_date,

    LOWER(TRIM(status)) AS status,

    total_amount,

    created_at,
    updated_at

FROM {{ source('retail_source', 'orders') }}
