SELECT
    customer_id,
    email

FROM {{ ref('stg_customers') }}

WHERE email IS NOT NULL
  AND email != LOWER(TRIM(email))
