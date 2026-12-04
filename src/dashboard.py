import sys
from pathlib import Path
from datetime import timedelta

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import text

# PROJECT CONFIGURATION

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.db import get_warehouse_engine


st.set_page_config(
    page_title="Online Retail Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


# DATABASE CONNECTION

@st.cache_resource
def get_engine():
    return get_warehouse_engine()


def run_query(query, params=None):
    with get_engine().connect() as connection:
        return pd.read_sql(
            text(query),
            connection,
            params=params or {},
        )


# DATE FILTER

@st.cache_data(ttl=300)
def get_date_bounds():

    query = """
        SELECT
            MIN(order_date)::date AS min_date,
            MAX(order_date)::date AS max_date
        FROM analytics.fact_orders
        WHERE order_status IN ('completed', 'complete')
    """

    result = run_query(query)

    return result.loc[0, "min_date"], result.loc[0, "max_date"]


# KPI DATA

def get_kpis(start_date, end_exclusive):

    query = """
        SELECT
            COALESCE(SUM(order_total_amount), 0) AS total_revenue,
            COUNT(order_id) AS completed_orders,
            COUNT(DISTINCT customer_id) AS customers,

            (
                SELECT COUNT(*)
                FROM analytics.fact_payments
                WHERE is_successful = TRUE
                  AND created_at >= :start_date
                  AND created_at < :end_exclusive
            ) AS successful_payments,

            (
                SELECT COUNT(*)
                FROM analytics.fact_payments
                WHERE created_at >= :start_date
                  AND created_at < :end_exclusive
            ) AS total_payments

        FROM analytics.fact_orders

        WHERE order_status IN ('completed', 'complete')
          AND order_date >= :start_date
          AND order_date < :end_exclusive
    """

    return run_query(
        query,
        {
            "start_date": start_date,
            "end_exclusive": end_exclusive,
        },
    ).iloc[0]


# MONTHLY REVENUE

def get_monthly_revenue(start_date, end_exclusive):

    query = """
        SELECT
            DATE_TRUNC('month', order_date)::date AS month,
            SUM(order_total_amount) AS revenue

        FROM analytics.fact_orders

        WHERE order_status IN ('completed', 'complete')
          AND order_date >= :start_date
          AND order_date < :end_exclusive

        GROUP BY 1
        ORDER BY 1
    """

    return run_query(
        query,
        {
            "start_date": start_date,
            "end_exclusive": end_exclusive,
        },
    )



# TOP PRODUCTS

def get_top_products(start_date, end_exclusive):

    query = """
        SELECT
            p.product_name,
            p.category_name,
            SUM(oi.net_amount) AS revenue,
            SUM(oi.quantity) AS units_sold

        FROM analytics.fact_order_items AS oi

        INNER JOIN analytics.dim_products AS p
            ON oi.product_id = p.product_id

        WHERE oi.order_status IN ('completed', 'complete')
          AND oi.is_valid_quantity = TRUE
          AND oi.order_date >= :start_date
          AND oi.order_date < :end_exclusive

        GROUP BY
            p.product_name,
            p.category_name

        ORDER BY revenue DESC
        LIMIT 10
    """

    return run_query(
        query,
        {
            "start_date": start_date,
            "end_exclusive": end_exclusive,
        },
    )


# CATEGORY REVENUE

def get_category_revenue(start_date, end_exclusive):

    query = """
        SELECT
            p.category_name,
            SUM(oi.net_amount) AS revenue

        FROM analytics.fact_order_items AS oi

        INNER JOIN analytics.dim_products AS p
            ON oi.product_id = p.product_id

        WHERE oi.order_status IN ('completed', 'complete')
          AND oi.is_valid_quantity = TRUE
          AND oi.order_date >= :start_date
          AND oi.order_date < :end_exclusive

        GROUP BY p.category_name
        ORDER BY revenue DESC
    """

    return run_query(
        query,
        {
            "start_date": start_date,
            "end_exclusive": end_exclusive,
        },
    )


# CUSTOMER SEGMENTS

def get_customer_segments(start_date, end_exclusive):

    query = """
        WITH customer_ltv AS (
            SELECT
                customer_id,
                SUM(order_total_amount) AS lifetime_value

            FROM analytics.fact_orders

            WHERE order_status IN ('completed', 'complete')
              AND order_date >= :start_date
              AND order_date < :end_exclusive

            GROUP BY customer_id
        ),

        ranked_customers AS (
            SELECT
                customer_id,
                lifetime_value,

                NTILE(5) OVER (
                    ORDER BY lifetime_value DESC
                ) AS customer_group

            FROM customer_ltv
        )

        SELECT
            CASE
                WHEN customer_group = 1 THEN 'Gold'
                WHEN customer_group IN (2, 3) THEN 'Silver'
                ELSE 'Bronze'
            END AS customer_segment,

            COUNT(*) AS customer_count,
            SUM(lifetime_value) AS total_lifetime_value

        FROM ranked_customers

        GROUP BY 1

        ORDER BY MIN(customer_group)
    """

    return run_query(
        query,
        {
            "start_date": start_date,
            "end_exclusive": end_exclusive,
        },
    )


# PAYMENT PERFORMANCE

def get_payment_performance(start_date, end_exclusive):

    query = """
        SELECT
            payment_method,
            COUNT(*) AS total_transactions,

            COUNT(*) FILTER (
                WHERE is_successful = TRUE
            ) AS successful_transactions,

            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE is_successful = TRUE
                ) / NULLIF(COUNT(*), 0),
                2
            ) AS success_rate

        FROM analytics.fact_payments

        WHERE created_at >= :start_date
          AND created_at < :end_exclusive

        GROUP BY payment_method
        ORDER BY success_rate DESC
    """

    return run_query(
        query,
        {
            "start_date": start_date,
            "end_exclusive": end_exclusive,
        },
    )


# NEW VS RETURNING CUSTOMERS

def get_customer_activity(start_date, end_exclusive):

    query = """
        WITH first_purchase AS (
            SELECT
                customer_id,
                MIN(order_date) AS first_order_date

            FROM analytics.fact_orders

            WHERE order_status IN ('completed', 'complete')

            GROUP BY customer_id
        ),

        monthly_activity AS (
            SELECT
                DATE_TRUNC('month', o.order_date)::date AS month,

                COUNT(DISTINCT CASE
                    WHEN DATE_TRUNC('month', o.order_date)
                       = DATE_TRUNC('month', fp.first_order_date)
                    THEN o.customer_id
                END) AS new_customers,

                COUNT(DISTINCT CASE
                    WHEN DATE_TRUNC('month', o.order_date)
                       > DATE_TRUNC('month', fp.first_order_date)
                    THEN o.customer_id
                END) AS returning_customers

            FROM analytics.fact_orders AS o

            INNER JOIN first_purchase AS fp
                ON o.customer_id = fp.customer_id

            WHERE o.order_status IN ('completed', 'complete')
              AND o.order_date >= :start_date
              AND o.order_date < :end_exclusive

            GROUP BY 1
        )

        SELECT
            month,
            new_customers,
            returning_customers

        FROM monthly_activity
        ORDER BY month
    """

    return run_query(
        query,
        {
            "start_date": start_date,
            "end_exclusive": end_exclusive,
        },
    )


# FORMATTING

def format_number(value):
    return f"{value:,.0f}"


def format_amount(value):
    return f"{value:,.2f}"


# MAIN DASHBOARD

st.title("📊 Online Retail Analytics Dashboard")

st.caption(
    "Business intelligence powered by PostgreSQL and dbt analytics marts."
)

st.divider()


try:

    # DATE FILTER

    st.sidebar.title("Dashboard Controls")

    min_date, max_date = get_date_bounds()

    selected_dates = st.sidebar.date_input(
        "Order date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    if not isinstance(selected_dates, (tuple, list)):
        st.warning("Please select a start and end date.")
        st.stop()

    if len(selected_dates) != 2:
        st.info("Please select both a start and end date.")
        st.stop()

    start_date, end_date = selected_dates

    if start_date > end_date:
        st.error("Start date cannot be after end date.")
        st.stop()

    end_exclusive = end_date + timedelta(days=1)

    st.sidebar.divider()

    if st.sidebar.button("🔄 Refresh dashboard"):
        st.cache_data.clear()
        st.rerun()

    st.sidebar.caption(
        "Read-only connection to the analytics schema."
    )


    # LOAD DATA

    with st.spinner("Loading retail analytics..."):

        kpis = get_kpis(start_date, end_exclusive)

        monthly_revenue = get_monthly_revenue(
            start_date, end_exclusive
        )

        top_products = get_top_products(
            start_date, end_exclusive
        )

        category_revenue = get_category_revenue(
            start_date, end_exclusive
        )

        customer_segments = get_customer_segments(
            start_date, end_exclusive
        )

        payment_performance = get_payment_performance(
            start_date, end_exclusive
        )

        customer_activity = get_customer_activity(
            start_date, end_exclusive
        )


    # KPI CARDS

    st.subheader("Business Overview")

    st.caption(
        f"Selected period: {start_date} to {end_date}"
    )

    total_revenue = float(kpis["total_revenue"])
    completed_orders = int(kpis["completed_orders"])
    customers = int(kpis["customers"])

    successful_payments = int(kpis["successful_payments"])
    total_payments = int(kpis["total_payments"])

    payment_rate = (
        successful_payments / total_payments * 100
        if total_payments > 0
        else 0
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Revenue", format_amount(total_revenue))
    col2.metric("Completed Orders", format_number(completed_orders))
    col3.metric("Customers", format_number(customers))
    col4.metric("Payment Success", f"{payment_rate:.2f}%")

    st.divider()


    # REVENUE ANALYSIS

    st.subheader("Revenue Analysis")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("**Monthly Revenue Trend**")

        if not monthly_revenue.empty:

            fig = px.line(
                monthly_revenue,
                x="month",
                y="revenue",
                markers=True,
                labels={
                    "month": "Month",
                    "revenue": "Revenue",
                },
            )

            fig.update_layout(
                hovermode="x unified",
                margin=dict(l=10, r=10, t=30, b=10),
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No revenue data available.")

    with col2:

        st.markdown("**Revenue by Product Category**")

        if not category_revenue.empty:

            fig = px.bar(
                category_revenue,
                x="category_name",
                y="revenue",
                labels={
                    "category_name": "Category",
                    "revenue": "Revenue",
                },
            )

            fig.update_layout(
                xaxis_tickangle=-35,
                margin=dict(l=10, r=10, t=30, b=10),
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No category revenue available.")

    st.divider()


    # PRODUCT PERFORMANCE

    st.subheader("Product Performance")

    if not top_products.empty:

        fig = px.bar(
            top_products.sort_values("revenue"),
            x="revenue",
            y="product_name",
            color="category_name",
            orientation="h",
            labels={
                "revenue": "Revenue",
                "product_name": "Product",
                "category_name": "Category",
            },
        )

        fig.update_layout(
            yaxis_title="",
            legend_title="Category",
            margin=dict(l=10, r=10, t=30, b=10),
        )

        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(
            top_products,
            use_container_width=True,
            hide_index=True,
        )

    else:
        st.info("No product data available.")

    st.divider()


    # CUSTOMER ANALYSIS

    st.subheader("Customer Analysis")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("**Customer Value Segments**")

        if not customer_segments.empty:

            fig = px.pie(
                customer_segments,
                names="customer_segment",
                values="customer_count",
                hole=0.45,
            )

            fig.update_layout(
                margin=dict(l=10, r=10, t=30, b=10),
            )

            st.plotly_chart(fig, use_container_width=True)

            st.dataframe(
                customer_segments,
                use_container_width=True,
                hide_index=True,
            )

        else:
            st.info("No customer segmentation data available.")

    with col2:

        st.markdown("**New vs Returning Customers**")

        if not customer_activity.empty:

            fig = px.bar(
                customer_activity,
                x="month",
                y=[
                    "new_customers",
                    "returning_customers",
                ],
                barmode="stack",
                labels={
                    "month": "Month",
                    "value": "Customers",
                    "variable": "Customer Type",
                },
            )

            fig.update_layout(
                legend_title="Customer Type",
                margin=dict(l=10, r=10, t=30, b=10),
            )

            st.plotly_chart(fig, use_container_width=True)

        else:
            st.info("No customer activity data available.")

    st.divider()


    # PAYMENT PERFORMANCE

    st.subheader("Payment Performance")

    if not payment_performance.empty:

        fig = px.bar(
            payment_performance,
            x="payment_method",
            y="success_rate",
            text="success_rate",
            labels={
                "payment_method": "Payment Method",
                "success_rate": "Success Rate (%)",
            },
        )

        fig.update_traces(
            texttemplate="%{text:.2f}%",
            textposition="outside",
        )

        fig.update_layout(
            yaxis_range=[0, 100],
            margin=dict(l=10, r=10, t=30, b=10),
        )

        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(
            payment_performance,
            use_container_width=True,
            hide_index=True,
        )

    else:
        st.info("No payment data available.")


    # FOOTER

    st.divider()

    st.caption(
        "Online Retail Data Platform | "
        "Python Ingestion · PostgreSQL · dbt · Streamlit"
    )


except Exception:

    st.error("The dashboard could not load its data.")

    with st.expander("Technical error details", expanded=True):
        st.exception(Exception)

    st.info(
        "Check the terminal for the full error details. "
        "Verify that PostgreSQL is running and the analytics "
        "models have been built."
    )
