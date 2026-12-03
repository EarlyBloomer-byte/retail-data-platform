-- QUESTION 5: New versus returning customers by month.

WITH completed_orders AS (

    -- Step 1: Select completed customer orders.
    SELECT
        order_id,
        customer_id,
        order_date

    FROM analytics.fact_orders

    WHERE LOWER(TRIM(order_status)) IN (
        'completed',
        'complete'
    )

),

first_purchase AS (

    -- Step 2: Find each customer's first completed purchase.
    SELECT
        customer_id,
        MIN(order_date) AS first_purchase_date

    FROM completed_orders

    GROUP BY customer_id

),

monthly_customer_activity AS (

    -- Step 3: Count new and returning customers per month.
    SELECT
        DATE_TRUNC('month', o.order_date)::DATE AS activity_month,

        COUNT(DISTINCT
            CASE
                WHEN DATE_TRUNC('month', o.order_date)
                     = DATE_TRUNC('month', f.first_purchase_date)
                THEN o.customer_id
            END
        ) AS new_customers,

        COUNT(DISTINCT
            CASE
                WHEN DATE_TRUNC('month', o.order_date)
                     > DATE_TRUNC('month', f.first_purchase_date)
                THEN o.customer_id
            END
        ) AS returning_customers

    FROM completed_orders AS o

    INNER JOIN first_purchase AS f
        ON o.customer_id = f.customer_id

    GROUP BY DATE_TRUNC('month', o.order_date)::DATE

)

-- Step 4: Display monthly customer activity.
SELECT
    activity_month,
    new_customers,
    returning_customers,

    new_customers + returning_customers
        AS total_active_customers

FROM monthly_customer_activity

ORDER BY activity_month;
