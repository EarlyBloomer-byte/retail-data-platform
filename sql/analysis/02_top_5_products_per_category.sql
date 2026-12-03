-- QUESTION 2: Top five products by revenue in each category.

WITH product_revenue AS (

    -- Step 1: Calculate revenue for each product.
    SELECT
        p.category_id,
        p.category_name,
        f.product_id,
        p.product_name,

        SUM(f.net_amount) AS total_revenue,

        SUM(f.quantity) AS units_sold

    FROM analytics.fact_order_items AS f

    INNER JOIN analytics.dim_products AS p
        ON f.product_id = p.product_id

    WHERE LOWER(TRIM(f.order_status)) IN (
        'completed',
        'complete'
    )
    AND f.is_valid_quantity = TRUE

    GROUP BY
        p.category_id,
        p.category_name,
        f.product_id,
        p.product_name

),

ranked_products AS (

    -- Step 2: Rank products within each category.
    SELECT
        category_id,
        category_name,
        product_id,
        product_name,
        total_revenue,
        units_sold,

        RANK() OVER (
            PARTITION BY category_id
            ORDER BY total_revenue DESC
        ) AS revenue_rank

    FROM product_revenue

)

-- Step 3: Return the top five products per category.
SELECT
    category_name,
    product_id,
    product_name,
    total_revenue,
    units_sold,
    revenue_rank

FROM ranked_products

WHERE revenue_rank <= 5

ORDER BY
    category_name,
    revenue_rank;
