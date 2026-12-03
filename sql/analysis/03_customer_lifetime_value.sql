-- QUESTION 3: Customer Lifetime Value (LTV) and customer segmentation.

WITH customer_ltv AS (

    -- Step 1: Calculate each customer's lifetime revenue.
    SELECT
        c.customer_id,

        CONCAT(c.first_name, ' ', c.last_name) AS customer_name,

        COUNT(o.order_id) AS total_orders,

        SUM(o.order_total_amount) AS lifetime_value

    FROM analytics.dim_customers AS c

    INNER JOIN analytics.fact_orders AS o
        ON c.customer_id = o.customer_id

    WHERE LOWER(TRIM(o.order_status)) IN (
        'completed',
        'complete'
    )

    GROUP BY
        c.customer_id,
        c.first_name,
        c.last_name

),

customer_segments AS (

    -- Step 2: Divide customers into five spending groups.
    SELECT
        customer_id,
        customer_name,
        total_orders,
        lifetime_value,

        NTILE(5) OVER (
            ORDER BY lifetime_value DESC
        ) AS spending_group

    FROM customer_ltv

)

-- Step 3: Assign Gold, Silver and Bronze tiers.
SELECT
    customer_id,
    customer_name,
    total_orders,
    lifetime_value,

    CASE
        WHEN spending_group = 1 THEN 'Gold'
        WHEN spending_group IN (2, 3) THEN 'Silver'
        ELSE 'Bronze'
    END AS customer_tier

FROM customer_segments

ORDER BY lifetime_value DESC;