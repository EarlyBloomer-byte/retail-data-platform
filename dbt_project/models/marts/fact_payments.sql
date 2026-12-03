{{
    config(
        materialized='table'
    )
}}

SELECT
    p.payment_id,
    p.order_id,
    p.payment_method,
    p.payment_status,

    s.status_group,
    s.is_successful,

    p.amount AS payment_amount,
    p.transaction_ref,
    p.paid_at,
    p.created_at,
    p.updated_at

FROM {{ ref('stg_payments') }} AS p

LEFT JOIN {{ ref('payment_status_mapping') }} AS s
    ON p.payment_status = s.payment_status
