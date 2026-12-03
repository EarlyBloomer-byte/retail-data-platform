-- QUESTION 4: Payment success rate by payment method.

SELECT
    payment_method,

    COUNT(*) AS total_transactions,

    SUM(
        CASE
            WHEN is_successful = TRUE THEN 1
            ELSE 0
        END
    ) AS successful_transactions,

    SUM(
        CASE
            WHEN is_successful = FALSE THEN 1
            ELSE 0
        END
    ) AS unsuccessful_transactions,

    ROUND(
        (
            SUM(
                CASE
                    WHEN is_successful = TRUE THEN 1
                    ELSE 0
                END
            )::NUMERIC
            / NULLIF(COUNT(*), 0)
        ) * 100,
        2
    ) AS success_rate

FROM analytics.fact_payments

GROUP BY payment_method

ORDER BY success_rate DESC;
