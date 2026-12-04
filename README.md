# Online Retail Data Platform

An end-to-end data engineering project that extracts retail data from a Supabase PostgreSQL source database, loads it into a local PostgreSQL data warehouse using Python, transforms it with dbt, and produces business insights through SQL analytics.

## 1. Project Overview

The Online Retail Data Platform demonstrates a complete data engineering workflow, from source data extraction to analytical reporting.

The project uses a Python-based ingestion pipeline to extract seven related tables from a Supabase PostgreSQL database and load them into a local PostgreSQL warehouse.

The raw data is stored in a staging schema, transformed into analytical models using dbt, and organised into dimension and fact tables to support business intelligence and reporting.

The project also implements incremental loading, pipeline execution tracking, logging, retry mechanisms, data quality validation, and SQL-based business analysis.

## 2. Project Objectives

The main objectives are to:

- Establish a connection to a remote PostgreSQL source database.
- Build a Python-based ETL ingestion pipeline.
- Load source data into a local PostgreSQL warehouse.
- Implement full-refresh and incremental loading strategies.
- Prevent duplicate records through idempotent loading.
- Track pipeline executions and incremental watermarks.
- Implement logging and connection retry mechanisms.
- Transform raw data into analytical models using dbt.
- Apply data quality tests and validate relationships.
- Develop SQL queries to answer important retail business questions.
- Document the architecture, data quality findings, and analytical results.

## 3. Architecture

The project follows a simple data warehouse architecture:

```mermaid
flowchart TD
    A["Supabase PostgreSQL<br/>Source Database"]
    B["Python Ingestion Pipeline"]
    C["Local PostgreSQL<br/>Staging Schema"]
    D["dbt Transformations"]
    E["Analytics Schema<br/>Dimensions and Facts"]
    F["SQL Business Analysis"]
    G["Business Insights"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G
```

### Data flow

1. **Source:** Retail data is stored in seven tables in the Supabase PostgreSQL database.
2. **Extraction:** Python connects to the source database and extracts records.
3. **Loading:** Extracted records are loaded into the local PostgreSQL staging schema.
4. **Transformation:** dbt cleans, standardises, tests, and transforms the staged data.
5. **Analytics:** Dimension and fact tables are created in the analytics schema.
6. **Analysis:** SQL queries answer five business questions and generate useful insights.

## 4. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Data extraction, loading, orchestration, and validation |
| PostgreSQL | Source database and local data warehouse |
| Supabase | Hosted PostgreSQL source database |
| SQLAlchemy | Database connections and SQL operations |
| psycopg2 | PostgreSQL database driver |
| Pandas | Data handling and profiling |
| python-dotenv | Environment variable management |
| dbt Core | Data transformation and testing |
| dbt-postgres | PostgreSQL adapter for dbt |
| Git | Version control |
| VS Code | Development environment |
| pgAdmin 4 | PostgreSQL database management |

## 5. Source Database

The source database contains seven related tables:

| Table | Description |
|---|---|
| categories | Product category information |
| customers | Customer records |
| addresses | Customer address information |
| products | Product catalogue |
| orders | Customer orders |
| order_items | Individual products within orders |
| payments | Payment transactions |

The source database is accessed using read-only credentials. All warehouse writes occur in the local PostgreSQL database.

## 6. Data Ingestion Pipeline

The ingestion pipeline was developed using Python.

It extracts records from the Supabase source database and loads them into the local PostgreSQL warehouse.

### Loading strategies

| Table | Loading strategy |
|---|---|
| categories | Full refresh |
| customers | Incremental |
| addresses | Incremental |
| products | Full refresh |
| orders | Incremental |
| order_items | Incremental |
| payments | Incremental |

### Pipeline features

The pipeline implements:

- Full-refresh loading for relatively static reference tables.
- Incremental loading using the `updated_at` timestamp.
- Watermark tracking in `staging.etl_watermarks`.
- Idempotent loading using PostgreSQL upsert operations.
- Chunked processing for large tables such as `order_items`.
- Connection retries with a maximum of three attempts.
- File and console logging.
- Pipeline execution tracking in `staging.pipeline_runs`.
- Failure status and error-message recording.

### Pipeline metadata

Two metadata tables are used:

**`staging.pipeline_runs`**

Tracks pipeline executions, including:

- Run ID
- Pipeline name
- Start and completion timestamps
- Execution status
- Rows extracted
- Rows loaded
- Error messages

**`staging.etl_watermarks`**

Tracks the last successful incremental loading timestamp for each table.

The ingestion process also handles future-dated source timestamps without allowing an invalid future watermark to prevent subsequent incremental extraction.

## 7. Data Profiling and Quality Checks

Data profiling was performed before transformation to understand the source data and identify potential quality issues.

### Source data volume

| Table | Records |
|---|---:|
| categories | 8 |
| customers | 310 |
| addresses | 465 |
| products | 48 |
| orders | 1,500 |
| order_items | 3,651 |
| payments | 1,583 |
| **Total** | **7,565** |

### Data quality findings

The profiling exercise identified:

- 15 customers without email addresses.
- 12 customers without phone numbers.
- All 465 address records have missing postal codes.
- 5 products have missing cost prices.
- 85 payment records have missing transaction references.
- 302 payment records have missing payment timestamps.
- 15 order-item records have future-dated timestamps.
- 5 order-item records have negative quantities.

### Referential integrity

All seven tested relationships returned zero orphaned records:

- addresses → customers
- products → categories
- orders → customers
- orders → addresses
- order_items → orders
- order_items → products
- payments → orders

Primary key uniqueness checks also passed.

The raw source values were preserved rather than silently modifying potentially meaningful records. Invalid quantities were flagged for analytical handling.

See [`docs/data_quality.md`](docs/data_quality.md) for the complete report.

## 8. dbt Transformation Layer

dbt Core was used to transform the raw staging tables into analytical models.

### Staging models

Seven staging models were created:

- `stg_categories`
- `stg_customers`
- `stg_addresses`
- `stg_products`
- `stg_orders`
- `stg_order_items`
- `stg_payments`

These models standardise text values, trim unnecessary whitespace, normalise email addresses, and handle empty strings.

### Analytics models

Five analytical models were created:

**Dimension tables**

- `dim_customers`
- `dim_products`

**Fact tables**

- `fact_orders`
- `fact_order_items`
- `fact_payments`

### Incremental transformation

`fact_orders` uses dbt incremental materialisation with a `delete+insert` strategy and a one-day lookback window.

This allows recently updated orders to be reprocessed while avoiding duplicate order records.

### Seed

A CSV seed named `payment_status_mapping.csv` was created to standardise payment-status classifications.

It maps payment statuses into business-friendly groups and provides a Boolean indicator for successful transactions.

### Testing

dbt tests cover:

- Primary key uniqueness.
- Not-null constraints.
- Relationship integrity.
- Accepted payment-status values.
- Email standardisation.
- Invalid order-item quantities.

The negative-quantity test is configured as a warning because five source records contain negative quantities that should be investigated rather than silently discarded.

The dbt documentation and lineage graph were generated and saved in `docs/dbt_lineage.png`.

## 9. Business Analysis

Five SQL analyses were developed using the analytics warehouse.

| No. | Business question | SQL file |
|---|---|---|
| 1 | Monthly revenue compared with the previous month | `01_monthly_revenue_vs_previous_month.sql` |
| 2 | Top five products by revenue in each category | `02_top_5_products_per_category.sql` |
| 3 | Customer lifetime value segmentation | `03_customer_lifetime_value.sql` |
| 4 | Payment success rate by payment method | `04_payment_success_by_method.sql` |
| 5 | New versus returning customers by month | `05_new_vs_returning_customers.sql` |

### Key findings

**Revenue performance**

- Total completed-order revenue: 46,247,960.
- October recorded the highest monthly revenue: 7,493,110.
- November revenue declined by 33.51% compared with October.

**Product performance**

- Smart Watch was the highest-revenue category leader, generating 3,319,750.
- Each of the eight product categories has five ranked products in the analysis.

**Customer lifetime value**

- 300 customers had at least one completed order.
- Gold customers had the highest average lifetime value: 315,976.92.
- Silver customers generated the highest combined lifetime value: 19,838,320.

**Payment performance**

- Overall payment success rate: 77.19%.
- Pay on delivery had the highest success rate: 79.55%.
- Card payments had the lowest success rate: 75.26%.

**Customer retention**

- October recorded the highest monthly active customer count: 92.
- Returning customer activity increased considerably through October.

For detailed SQL logic, results, and interpretations, see [`docs/sql_analysis.md`](docs/sql_analysis.md).

## 10. Project Structure

```text
retail-data-platform/
│
├── dbt_project/
│   ├── models/
│   │   ├── staging/
│   │   └── marts/
│   ├── seeds/
│   ├── tests/
│   ├── macros/
│   ├── dbt_project.yml
│   └── ...
│
├── docs/
│   ├── data_quality.md
│   ├── sql_analysis.md
│   ├── erd.md
│   └── dbt_lineage.png
│
├── logs/
│   └── pipeline.log
│
├── sql/
│   ├── warehouse_ddl.sql
│   ├── ingestion_metadata.sql
│   └── analysis/
│       ├── 01_monthly_revenue_vs_previous_month.sql
│       ├── 02_top_5_products_per_category.sql
│       ├── 03_customer_lifetime_value.sql
│       ├── 04_payment_success_by_method.sql
│       └── 05_new_vs_returning_customers.sql
│
├── src/
│   ├── config.py
│   ├── db.py
│   ├── loader.py
│   ├── logger.py
│   ├── pipeline.py
│   └── ...
│
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

*Note: The structure above highlights the main project components. Additional test and exploration scripts may also be present.*

## 11. Setup and Installation

### Prerequisites

Install or configure:

- Python 3
- PostgreSQL
- Git
- dbt Core with the PostgreSQL adapter
- VS Code (recommended)
- pgAdmin 4 (optional, for database administration)

### Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd retail-data-platform
```

### Create a virtual environment

On Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

On Windows:

```powershell
python -m venv .venv
.venv\Scripts\activate
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Configure environment variables

Create a `.env` file in the project root using `.env.example` as a template.

Configure the following variables:

```dotenv
SOURCE_DB_HOST=
SOURCE_DB_PORT=
SOURCE_DB_NAME=postgres
SOURCE_DB_USER=
SOURCE_DB_PASSWORD=

WAREHOUSE_DB_HOST=localhost
WAREHOUSE_DB_PORT=5432
WAREHOUSE_DB_NAME=retail_dw
WAREHOUSE_DB_USER=postgres
WAREHOUSE_DB_PASSWORD=
```

Use your own authorised database credentials.

**Security:** Never commit `.env` or expose database passwords in source code or public repositories.

### Create the local warehouse database

Create a PostgreSQL database named:

```sql
CREATE DATABASE retail_dw;
```

Connect to the database and execute:

- `sql/warehouse_ddl.sql`
- `sql/ingestion_metadata.sql`

These scripts create the staging tables and ingestion metadata tables.

## 12. Running the Pipeline

Activate the virtual environment and execute:

```bash
python -m src.pipeline
```

The pipeline will:

1. Connect to the source database.
2. Connect to the local warehouse.
3. Register a pipeline execution.
4. Load the seven source tables.
5. Update incremental watermarks.
6. Record the execution result.
7. Write logs to `logs/pipeline.log`.

## 13. Running dbt

Move into the dbt project directory:

```bash
cd dbt_project
```

Check the connection:

```bash
dbt debug
```

Load the seed:

```bash
dbt seed
```

Run the models:

```bash
dbt run
```

Run the tests:

```bash
dbt test
```

Generate the documentation:

```bash
dbt docs generate
```

Serve the documentation locally:

```bash
dbt docs serve
```

The documentation site includes model descriptions and the transformation lineage graph.

## 14. To Launch the Dashboard
From the project root, run

```bash
streamlit src/dashboard.py
```

## 15. Documentation

Additional project documentation is available in the `docs/` directory.

| Document | Description |
|---|---|
| `data_quality.md` | Data profiling and quality findings |
| `sql_analysis.md` | Five business analyses and their interpretations |
| `erd.md` | Source/staging and analytics warehouse ERDs |
| `dbt_lineage.png` | Screenshot of the dbt lineage graph |

## 16. Limitations and Considerations

- Some source records contain missing values.
- Five order-item records have negative quantities; their business meaning requires further investigation.
- Fifteen order-item records have future-dated timestamps.
- The source data does not specify its currency.
- December 2026 results are incomplete.
- Customer lifetime value represents observed completed-order revenue, not profit or predicted future value.
- Refunded payments are classified as unsuccessful for the payment success metric, although the original payment may have succeeded.

These limitations are documented to ensure that analytical findings are interpreted carefully.

## 17. Conclusion

The Online Retail Data Platform demonstrates an end-to-end data engineering workflow using Python, PostgreSQL, and dbt.

It covers data extraction, ingestion, incremental loading, pipeline monitoring, data quality validation, dimensional modelling, transformation testing, and SQL business analysis.

The project provides a foundation for building reliable retail analytics systems and demonstrates practical data engineering skills across the complete data pipeline.

---

**Project:** Online Retail Data Platform  
**Data source:** Supabase PostgreSQL  
**Data warehouse:** PostgreSQL  
**Ingestion:** Python  
**Transformation:** dbt Core  
**Analysis:** SQL