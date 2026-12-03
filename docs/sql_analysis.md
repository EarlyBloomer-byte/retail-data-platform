# SQL Business Analysis – Online Retail Data Platform

## 1. Introduction

This document presents the five business analyses performed on the Online Retail Data Platform warehouse.

The analyses use the dimensional models created with dbt:

- `analytics.dim_customers`
- `analytics.dim_products`
- `analytics.fact_orders`
- `analytics.fact_order_items`
- `analytics.fact_payments`

The SQL scripts are stored in `sql/analysis/`.

The objective is to transform the warehouse data into useful business insights about revenue performance, product sales, customer value, payment performance, and customer retention.

**Important analytical decisions:**

- Revenue calculations include orders with statuses `completed` and `complete`. Both values occur in the source data.
- Product revenue analysis excludes order items with zero or negative quantities.
- Customer lifetime value is based on observed completed-order revenue, not profit or predicted future spending.
- December 2026 figures are incomplete because the analysis was performed on 3 December 2026.
- The source dataset does not identify the currency, so monetary figures are reported in the source currency units.

---

## 2. Monthly Revenue Compared with the Previous Month

**SQL file:** `sql/analysis/01_monthly_revenue_vs_previous_month.sql`

### Business question

How much revenue does the business generate each month, and how does monthly revenue compare with the previous month?

### SQL approach

The analysis uses:

1. A Common Table Expression (CTE) to calculate monthly revenue.
2. `DATE_TRUNC()` to group completed orders by month.
3. `SUM()` to calculate monthly revenue.
4. `LAG()` to retrieve the previous month's revenue.
5. Revenue difference and percentage-change calculations to measure performance.

Only orders with statuses `completed` and `complete` are included.

### Results

| Month | Revenue | Previous Month Revenue | Change (%) |
|---|---:|---:|---:|
| January | 285,475 | NULL | NULL |
| February | 2,276,875 | 285,475 | 697.57% |
| March | 2,226,680 | 2,276,875 | -2.20% |
| April | 3,568,210 | 2,226,680 | 60.25% |
| May | 3,291,310 | 3,568,210 | -7.76% |
| June | 4,399,015 | 3,291,310 | 33.66% |
| July | 5,400,250 | 4,399,015 | 22.76% |
| August | 5,784,705 | 5,400,250 | 7.12% |
| September | 6,369,035 | 5,784,705 | 10.10% |
| October | 7,493,110 | 6,369,035 | 17.65% |
| November | 4,982,180 | 7,493,110 | -33.51% |
| December | 171,115 | 4,982,180 | -96.57% |

### Key findings

- Total completed-order revenue across the observed period was **46,247,960**.
- October recorded the highest monthly revenue: **7,493,110**.
- January recorded the lowest monthly revenue: **285,475**.
- February experienced the largest month-on-month increase: **697.57%**.
- November revenue declined by **33.51%** compared with October.
- December's apparent decline of **96.57%** should not be treated as a full-month performance result because December data was incomplete.

### Business interpretation

Revenue generally increased from January through October, suggesting improving sales performance during most of the observed period.

The decline in November deserves further investigation. Possible areas to investigate include order volume, product availability, customer activity, and seasonal purchasing patterns.

December should be excluded from full-month comparisons until the month is complete.

---

## 3. Top Five Products by Revenue in Each Category

**SQL file:** `sql/analysis/02_top_5_products_per_category.sql`

### Business question

Which five products generate the highest revenue within each product category?

### SQL approach

The analysis:

1. Joins `fact_order_items` with `dim_products`.
2. Calculates product revenue using the net amount after discounts.
3. Groups sales by product and category.
4. Uses `RANK()` with `PARTITION BY category_id` to rank products separately within each category.
5. Returns products with a rank of five or better.

Only completed orders are included, and records with invalid quantities are excluded using `is_valid_quantity = TRUE`.

### Category leaders

| Category | Highest-Revenue Product | Revenue | Units Sold |
|---|---|---:|---:|
| Beauty & Personal Care | Perfume Spray | 1,392,000 | 101 |
| Books & Stationery | Paperback Novel | 431,000 | 90 |
| Electronics | Smart Watch | 3,319,750 | 101 |
| Fashion | Canvas Sneakers | 1,851,150 | 93 |
| Groceries | Tomato Paste Carton | 1,050,600 | 91 |
| Home & Kitchen | Blender | 2,653,000 | 99 |
| Sports & Outdoors | Dumbbell Set | 1,907,100 | 110 |
| Toys & Games | Remote Control Car | 1,542,000 | 108 |

The complete query returns five products per category, giving 40 product-ranking records across the eight categories.

### Key findings

- Smart Watch is the highest-revenue category leader, generating **3,319,750**.
- Paperback Novel is the lowest-revenue category leader among the eight categories, generating **431,000**.
- Football recorded 124 units sold among the displayed top-five products, demonstrating that the highest sales volume does not always correspond to the highest revenue.
- The top-performing products differ across categories.

### Business interpretation

The business can use these results to identify products that contribute significantly to revenue within each category.

High-revenue products may deserve stronger inventory availability and promotional support.

The difference between product sales volume and revenue also shows why businesses should evaluate both measures rather than relying on units sold alone.

---

## 4. Customer Lifetime Value Segmentation

**SQL file:** `sql/analysis/03_customer_lifetime_value.sql`

### Business question

How much revenue has each customer generated, and how can customers be grouped according to their lifetime value?

### SQL approach

The analysis:

1. Joins `dim_customers` with `fact_orders`.
2. Includes only completed orders (`completed` and `complete`).
3. Calculates each customer's lifetime value using `SUM(order_total_amount)`.
4. Counts completed orders for each customer.
5. Uses `NTILE(5)` to divide customers into five groups based on lifetime value.
6. Assigns customer tiers:
   - Gold: first group.
   - Silver: second and third groups.
   - Bronze: fourth and fifth groups.

Customers without a completed order are excluded because they have no observed completed-order revenue.

### Example customers

| Customer | Completed Orders | Lifetime Value | Tier |
|---|---:|---:|---|
| Halima Salami | 8 | 622,750 | Gold |
| Segun Adeyemi | 10 | 525,765 | Gold |
| Ngozi Musa | 6 | 440,095 | Gold |
| Blessing Lawal | 6 | 427,515 | Gold |
| Chioma Nwosu | 8 | 415,590 | Gold |

### Customer tier summary

| Tier | Customers | Total Lifetime Value | Average Lifetime Value |
|---|---:|---:|---:|
| Gold | 60 | 18,958,615 | 315,976.92 |
| Silver | 120 | 19,838,320 | 165,319.33 |
| Bronze | 120 | 7,451,025 | 62,091.88 |
| **Total** | **300** | **46,247,960** | — |

### Key findings

- The analysis identified 300 customers with at least one completed order.
- Gold customers represent 20% of the analysed customer group.
- Silver customers represent 40%.
- Bronze customers represent 40%.
- Gold customers have the highest average lifetime value.
- Silver customers collectively generate the largest total lifetime value because the tier contains twice as many customers as Gold.

### Business interpretation

Gold customers are valuable to the business and may benefit from loyalty rewards, exclusive offers, and personalised engagement.

Silver customers represent an opportunity for customer development. Targeted campaigns could encourage more frequent purchases or higher-value orders.

Bronze customers may benefit from engagement campaigns designed to improve purchasing activity.

**Limitation:** This is historical customer value based on the available dataset. It does not represent customer profit, future spending predictions, or necessarily each customer's entire purchasing history.

---

## 5. Payment Success Rate by Payment Method

**SQL file:** `sql/analysis/04_payment_success_by_method.sql`

### Business question

Which payment methods have the highest successful transaction rates?

### SQL approach

The analysis uses `fact_payments` and the payment-status mapping seed.

It:

1. Groups payment transactions by payment method.
2. Counts successful and unsuccessful transactions.
3. Calculates the total transaction count.
4. Calculates the success rate as a percentage.

The seed maps payment statuses as follows:

| Payment Status | Status Group | Successful? |
|---|---|---|
| successful | completed | true |
| failed | unsuccessful | false |
| pending | in_progress | false |
| refunded | reversed | false |

Refunded transactions are treated as not successful for this metric. This does not necessarily mean the original payment attempt failed.

### Results

| Payment Method | Total Transactions | Successful | Unsuccessful | Success Rate |
|---|---:|---:|---:|---:|
| pay_on_delivery | 313 | 249 | 64 | 79.55% |
| bank_transfer | 349 | 277 | 72 | 79.37% |
| wallet | 307 | 233 | 74 | 75.90% |
| ussd | 327 | 247 | 80 | 75.54% |
| card | 287 | 216 | 71 | 75.26% |
| **Total** | **1,583** | **1,222** | **361** | **77.19%** |

### Key findings

- Overall payment success rate was **77.19%**.
- Pay on delivery had the highest success rate at **79.55%**.
- Bank transfer had the second-highest success rate at **79.37%**.
- Bank transfer recorded the highest transaction volume with 349 transactions.
- Card payments had the lowest success rate at **75.26%**.

### Business interpretation

The business can use these results to monitor payment performance and identify payment methods that may require improvement.

Card payments had the lowest observed success rate, so the business could investigate transaction failures, payment-provider reliability, and customer checkout experience.

However, the differences between payment methods are relatively small. Additional investigation is needed before making major payment-system decisions.

---

## 6. New vs Returning Customers by Month

**SQL file:** `sql/analysis/05_new_vs_returning_customers.sql`

### Business question

How many new and returning customers make purchases each month?

### SQL approach

The analysis:

1. Identifies completed orders.
2. Uses `MIN(order_date)` to find each customer's first observed completed purchase.
3. Groups customer activity by month.
4. Classifies a customer as new in the month of their first observed completed purchase.
5. Classifies a customer as returning when they make another completed purchase in a later month.
6. Uses distinct customer counts to avoid counting the same customer multiple times within a monthly category.

### Results

| Month | New Customers | Returning Customers | Total Active Customers |
|---|---:|---:|---:|
| January | 6 | 0 | 6 |
| February | 43 | 1 | 44 |
| March | 31 | 6 | 37 |
| April | 37 | 17 | 54 |
| May | 33 | 28 | 61 |
| June | 35 | 42 | 77 |
| July | 28 | 48 | 76 |
| August | 28 | 59 | 87 |
| September | 21 | 67 | 88 |
| October | 19 | 73 | 92 |
| November | 19 | 58 | 77 |
| December | 0 | 5 | 5 |

### Key findings

- The analysis identified 300 customers with completed purchases.
- February recorded the highest number of new customers: 43.
- October recorded the highest number of active customers: 92.
- Returning customers increased from 1 in February to 73 in October.
- New customer counts generally declined after February.
- December's figures are incomplete.

### Business interpretation

The increase in returning customers suggests that repeat purchasing became more significant as the year progressed.

The business should continue monitoring customer retention and investigate which products, promotions, or customer experiences encourage repeat purchases.

The decline in new customer counts after February may also justify reviewing customer acquisition strategies.

**Limitation:** First purchase means the first completed purchase observed in this dataset. It may not be the customer's actual first purchase if earlier transaction history is unavailable.

---

## 7. Overall Business Insights

The five analyses provide several useful observations:

1. **Revenue performance:** Revenue increased through October before declining in November. December is incomplete and should not be compared as a full month.
2. **Product performance:** Each category has identifiable leading products. These products can inform inventory and promotional decisions.
3. **Customer value:** Gold customers have the highest average lifetime value, while Silver customers collectively contribute the largest total value.
4. **Payment performance:** Overall payment success was 77.19%, with pay on delivery recording the highest success rate.
5. **Customer retention:** Returning customer activity increased considerably through October, highlighting the importance of customer retention.

## 8. Technical Concepts Demonstrated

The five SQL analyses demonstrate practical use of:

- Common Table Expressions (CTEs)
- Aggregate functions: `SUM()`, `COUNT()`, and `MIN()`
- Date functions: `DATE_TRUNC()` and date casting
- Window functions: `LAG()`, `RANK()`, and `NTILE()`
- Conditional logic using `CASE`
- Joins between fact and dimension tables
- Percentage and month-on-month calculations
- Customer segmentation
- Data filtering and business-rule implementation

## 9. Conclusion

The five business questions demonstrate how raw retail data can be transformed into useful business information through SQL analytics and dimensional modelling.

The analyses provide insight into revenue trends, product performance, customer value, payment reliability, and customer retention.

Together with the Python ingestion pipeline and dbt transformation layer, these SQL queries complete the analytical component of the Online Retail Data Platform capstone.

---

**Project:** Online Retail Data Platform  
**Analysis layer:** PostgreSQL Analytics Warehouse  
**Transformation tool:** dbt  
**Ingestion tool:** Python  
**SQL analysis scripts:** `sql/analysis/`