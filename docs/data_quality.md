
# Online Retail Data Platform
# Data Quality Assessment Report

## 1. Introduction

This report documents the data quality assessment performed on the
Online Retail source database before transforming the data into
analytics-ready models.

The assessment was conducted as part of the Online Retail Data
Platform capstone project.

The source database is hosted on Supabase PostgreSQL, while the
local PostgreSQL database (`retail_dw`) serves as the data warehouse.

The assessment focuses on:

- Source table completeness and record counts.
- Missing and nullable values.
- Primary-key uniqueness.
- Foreign-key and referential integrity.
- Duplicate business identifiers.
- Payment data consistency.
- Timestamp anomalies.
- Invalid order-item quantities.
- Validation of records loaded into staging.

The raw source data is preserved in the warehouse staging layer.
Identified anomalies are not silently modified during ingestion.

---

## 2. Source Database Overview

The source database contains seven tables within the `shop` schema.

| Source Table | Record Count |
|---|---:|
| categories | 8 |
| customers | 310 |
| addresses | 465 |
| products | 48 |
| orders | 1,500 |
| order_items | 3,651 |
| payments | 1,583 |
| **Total** | **7,565** |

These counts represent the source database records observed
during the initial exploration.

### 2.1 Source-to-Warehouse Architecture

The ingestion architecture is:

```text
Supabase PostgreSQL
       |
       | Python Extraction
       v
Local PostgreSQL
       |
       v
Staging Schema
       |
       | dbt Transformations
       v
Analytics Models
```

The source database is accessed using read-only credentials.
All ingestion writes are directed to the local warehouse.

---

## 3. Missing Value Assessment

The source tables were profiled to identify columns containing
NULL values.

### 3.1 Missing Value Summary

| Table | Column | NULL Records |
|---|---|---:|
| customers | email | 15 |
| customers | phone | 12 |
| addresses | postal_code | 465 |
| products | cost_price | 5 |
| payments | transaction_ref | 85 |
| payments | paid_at | 302 |

Other profiled columns did not contain missing values.

### 3.2 Interpretation and Treatment

**Customers**

- 15 customer records have no email address.
- 12 customer records have no phone number.
- These values may represent optional customer contact information.
- NULL values will be preserved rather than replaced with invented data.

**Addresses**

- All 465 address records have NULL postal codes.
- Postal codes are therefore unavailable in the current source dataset.
- The missing values will be preserved in staging.

**Products**

- Five products have no recorded cost price.
- Missing cost prices may affect profit and margin calculations.
- These values will remain NULL until a reliable source is available.

**Payments**

- 85 payment records have no transaction reference.
- 302 payment records have no payment timestamp.
- Further investigation revealed that the missing values are
  associated with payment statuses, as described in Section 6.

---

## 4. Primary-Key and Duplicate Assessment

All seven source tables were checked for:

- NULL primary-key values.
- Duplicate primary-key values.

### 4.1 Results

| Table | NULL Primary Keys | Duplicate Primary Keys |
|---|---:|---:|
| categories | 0 | 0 |
| customers | 0 | 0 |
| addresses | 0 | 0 |
| products | 0 | 0 |
| orders | 0 | 0 |
| order_items | 0 | 0 |
| payments | 0 | 0 |

### 4.2 Business Identifier Uniqueness

Additional checks were performed on:

| Table | Column | Duplicate Values |
|---|---|---:|
| categories | category_name | 0 |
| products | sku | 0 |

**Assessment:** All primary keys were unique and non-NULL.
The additional business identifiers checked also contained
no duplicates.

---

## 5. Referential Integrity Assessment

Foreign-key relationships were checked by comparing child-table
references against their corresponding parent-table identifiers.

### 5.1 Results

| Child Table | Foreign Key | Parent Table | Orphaned Records |
|---|---|---|---:|
| addresses | customer_id | customers | 0 |
| products | category_id | categories | 0 |
| orders | customer_id | customers | 0 |
| orders | shipping_address_id | addresses | 0 |
| order_items | order_id | orders | 0 |
| order_items | product_id | products | 0 |
| payments | order_id | orders | 0 |

### 5.2 Assessment

All seven tested relationships passed.

No orphaned records were identified.

This indicates that the observed foreign-key references point
to existing parent records.

The raw staging tables intentionally do not enforce these
foreign-key constraints. Relationship validation will be
maintained during downstream transformations and testing.

---

## 6. Payment Data Quality Assessment

The payments table contains 1,583 records.

Payment statuses were examined to understand the missing
transaction references and payment timestamps.

### 6.1 Payment Status Summary

| Payment Status | Records | Missing paid_at | Missing transaction_ref |
|---|---:|---:|---:|
| successful | 1,222 | 0 | 0 |
| failed | 217 | 217 | 0 |
| pending | 85 | 85 | 85 |
| refunded | 59 | 0 | 0 |
| **Total** | **1,583** | **302** | **85** |

### 6.2 Findings

**Successful payments**

All 1,222 successful payment records have both a payment
timestamp and transaction reference.

**Failed payments**

All 217 failed payments have no `paid_at` timestamp.
However, their transaction references are present.

**Pending payments**

All 85 pending payments have neither a payment timestamp
nor a transaction reference.

**Refunded payments**

All 59 refunded payments have both fields populated.

### 6.3 Assessment

The missing payment fields appear to be associated with
payment status rather than being randomly distributed.

The observed patterns will be preserved in staging.

Downstream payment analysis should distinguish successful,
failed, pending, and refunded transactions rather than treating
all payment records as completed transactions.

---

## 7. Timestamp Anomaly Assessment

The `created_at` and `updated_at` columns were inspected
to identify future-dated records.

### 7.1 Findings

| Table | Timestamp Observation |
|---|---|
| categories | Latest updated_at: 2025-10-19 |
| customers | Latest updated_at: 2026-11-23 |
| addresses | Latest updated_at: 2026-11-23 |
| products | Latest updated_at: 2025-10-19 |
| orders | Latest updated_at: 2026-11-23 |
| order_items | 15 records dated 2026-12-13 |
| payments | Latest updated_at: 2026-11-23 |

The source database clock during the assessment was
2026-12-02.

Therefore, the 15 order-item records dated 2026-12-13
were future-dated relative to the source database time.

### 7.2 Further Investigation

All 15 records shared the same `created_at` and `updated_at`
timestamp:

`2026-12-13 04:26:23.138557+00:00`

The affected records were associated with orders:

- 250
- 500
- 750
- 1000
- 1250
- 1500

The associated order dates were also dated December 13, 2026.

The parent orders had earlier creation timestamps of
November 23, 2026.

This suggests that the records may belong to a generated
or future-dated sample-data batch. However, the exact
business reason has not been established.

### 7.3 Treatment

The future-dated records were not deleted or modified.

The ingestion process includes a safeguard that prevents
future timestamps from advancing incremental watermarks
beyond the source database's current time.

This helps prevent future-dated records from causing
incorrect incremental loading behaviour.

---

## 8. Order Item Quantity Assessment

The `order_items` table contains 3,651 records.

Quantity values were examined for zero and negative values.

### 8.1 Findings

| Metric | Value |
|---|---:|
| Total order-item records | 3,651 |
| Minimum quantity | -1 |
| Maximum quantity | 3 |
| Records with negative quantity | 5 |
| Records with zero quantity | 0 |

### 8.2 Negative Quantity Records

Five records were found with a quantity of -1.

| Order Item ID | Order ID | Product ID | Quantity |
|---:|---:|---:|---:|
| 742 | 300 | 3 | -1 |
| 1491 | 600 | 47 | -1 |
| 2224 | 900 | 16 | -1 |
| 2961 | 1200 | 5 | -1 |
| 3689 | 1500 | 48 | -1 |

The record with order item ID 3689 belongs to order 1500,
which has a cancelled status.

### 8.3 Assessment and Treatment

Negative quantities may represent returns, corrections,
or invalid source records.

The available source information does not establish
which interpretation is correct.

Therefore:

- The original quantities will be preserved in staging.
- Negative quantities will be flagged in downstream models.
- Sales calculations will explicitly account for invalid
  or potentially return-related quantities.
- No quantity will be silently converted to a positive value.

Further business clarification would be required before
classifying these records as returns.

---

## 9. Staging Data Validation

After ingestion, the local warehouse staging tables were
compared with their corresponding source tables.

### 9.1 Initial Load Validation

| Table | Source Records | Staging Records |
|---|---:|---:|
| categories | 8 | 8 |
| customers | 310 | 310 |
| addresses | 465 | 465 |
| products | 48 | 48 |
| orders | 1,500 | 1,500 |
| order_items | 3,651 | 3,651 |
| payments | 1,583 | 1,583 |
| **Total** | **7,565** | **7,565** |

### 9.2 Validation Results

The following checks were completed:

- All seven tables loaded successfully.
- Source and staging row counts matched.
- No duplicate primary-key groups were detected in staging.
- Incremental watermarks were saved.
- Repeated loads did not create duplicate records.
- Full refresh tables were successfully reloaded.
- Incremental tables processed records using `updated_at`.

**Overall result: PASS**

---

## 10. Ingestion Reliability Assessment

The Python ingestion pipeline was tested for repeatability,
execution tracking, logging, and connection failures.

### 10.1 Idempotency

The categories table was loaded twice.

Both executions processed eight records, while the staging
table continued to contain eight records.

The incremental customer load was also repeated.
The boundary record was reprocessed, but the upsert operation
prevented duplicate records.

**Result: PASS**

### 10.2 Pipeline Orchestration

A single pipeline command executes all seven table loads
in the configured processing order.

The pipeline records execution details in:

`staging.pipeline_runs`

Recorded metadata includes:

- Run ID.
- Pipeline name.
- Start time.
- Completion time.
- Execution status.
- Rows extracted.
- Rows loaded.
- Error message.

### 10.3 File-Based Logging

Execution logs are written to:

`logs/pipeline.log`

The logger records table processing events, row counts,
connection results, errors, and pipeline completion.

### 10.4 Connection Retry

The connection retry mechanism was tested using deliberately
invalid connection details.

The application attempted to connect three times, with
two-second and four-second delays between attempts.

After the third failure, it raised the expected
`ConnectionError`.

**Result: PASS**

### 10.5 Failure and Recovery

A complete failed-pipeline and successful-recovery demonstration
is still to be documented after its execution.

---

## 11. Summary of Data Quality Findings

| Assessment Area | Result |
|---|---|
| Source table completeness | 7 tables profiled |
| Primary-key uniqueness | PASS |
| Business identifier uniqueness | PASS |
| Referential integrity | PASS |
| Missing values | Identified and documented |
| Payment consistency | Status-related patterns identified |
| Future timestamps | 15 records identified |
| Negative quantities | 5 records identified |
| Source-to-staging counts | PASS |
| Duplicate staging records | PASS |
| Idempotent loading | PASS |
| Pipeline logging | PASS |
| Connection retry | PASS |

### Failure and Recovery Demonstration

A controlled failure was introduced when the pipeline reached the
customers table.

- Run 5 was recorded with status `failed`.
- The pipeline had successfully loaded 8 category records before failure.
- The intentional error message was saved in the pipeline metadata.
- A subsequent normal execution (Run 6) completed successfully.
- Run 6 recorded 103 extracted and 103 loaded rows.

An earlier execution (Run 4) remained in the `running` state without
a completion record. During the audit, it was manually marked as
failed with an explanatory message.

This demonstrates failure recording and successful rerun recovery.
---

## 12. Downstream Transformation

The following will guide the dbt transformation
layer.

1. Preserve raw source values in staging models.
2. Standardize text fields where necessary.
3. Add tests for primary-key uniqueness and non-NULL values.
4. Validate relationships between customers, addresses,
   products, orders, order items, and payments.
5. Flag negative order-item quantities.
6. Exclude future-dated records from time-based reporting
   until their business meaning is established.
7. Handle missing product cost prices carefully in
   profitability calculations.
8. Separate successful, failed, pending, and refunded
   payments in payment analysis.
9. Use explicit business rules for revenue calculations.
10. Document transformation assumptions and data exclusions.

---

## 13. Conclusion

The source database was successfully explored and profiled,
and the initial ingestion process loaded all seven source
tables into the local PostgreSQL warehouse.

The assessment identified missing values, payment-status
patterns, future-dated order items, and negative quantities.

Primary-key uniqueness, business identifier uniqueness,
referential integrity, and source-to-staging record counts
passed the performed checks.

The ingestion pipeline also demonstrated repeatable loading,
execution tracking, file-based logging, and connection retry.

The staging layer is therefore ready for the next phase:
data transformation and analytical modelling with dbt.
