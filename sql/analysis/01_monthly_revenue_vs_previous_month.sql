-- QUESTION 1:Monthly revenue compared with the previous month.

WITH monthly_revenue AS (

    -- Step 1: Calculate monthly revenue.
    SELECT
        DATE_TRUNC('month', order_date)::DATE AS revenue_month,

        SUM(order_total_amount) AS monthly_revenue,

        COUNT(*) AS completed_orders

    FROM analytics.fact_orders

    WHERE LOWER(TRIM(order_status)) IN (
        'completed',
        'complete'
    )

    GROUP BY DATE_TRUNC('month', order_date)::DATE

),

revenue_comparison AS (

    -- Step 2: Get the previous month's revenue.
    SELECT
        revenue_month,
        monthly_revenue,
        completed_orders,

        LAG(monthly_revenue) OVER (
            ORDER BY revenue_month
        ) AS previous_month_revenue

    FROM monthly_revenue

)

-- Step 3: Calculate revenue differences and growth.
SELECT
    revenue_month,

    monthly_revenue,

    previous_month_revenue,

    monthly_revenue - previous_month_revenue
        AS revenue_difference,

    ROUND(
        (
            (monthly_revenue - previous_month_revenue)
            / NULLIF(previous_month_revenue, 0)
        ) * 100,
        2
    ) AS percentage_change,

    completed_orders

FROM revenue_comparison

ORDER BY revenue_month;