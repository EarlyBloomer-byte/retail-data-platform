# Entity Relationship Diagram (ERD)
## Online Retail Data Platform

## 1. Introduction

This document describes the database structure and relationships in the Online Retail Data Platform.

The project uses a PostgreSQL source database hosted on Supabase, a local PostgreSQL data warehouse, Python for data ingestion, and dbt for data transformation and modelling.

The ERD is divided into two sections:

1. Source and staging database relationships.
2. Analytics warehouse dimensional model.

---

## 2. Source Database and Staging ERD

The source database contains seven tables. The Python ingestion pipeline extracts these tables and loads them into the local warehouse's `staging` schema.

The staging tables preserve the original source structure and primary keys. Relationships are validated through data quality checks rather than enforced using foreign key constraints in the raw staging layer.

### Source and staging relationship diagram

```mermaid
erDiagram
    CUSTOMERS ||--o{ ADDRESSES : has
    CUSTOMERS ||--o{ ORDERS : places
    ADDRESSES o|--o{ ORDERS : ships_to
    CATEGORIES ||--o{ PRODUCTS : contains
    ORDERS ||--|{ ORDER_ITEMS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : appears_in
    ORDERS ||--o{ PAYMENTS : has

    CUSTOMERS {
        bigint customer_id PK
        text first_name
        text last_name
        text email
        text phone
        date signup_date
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    ADDRESSES {
        bigint address_id PK
        bigint customer_id FK
        text address_type
        text address_line
        text city
        text state
        text country
        text postal_code
        boolean is_default
        timestamptz created_at
        timestamptz updated_at
    }

    CATEGORIES {
        integer category_id PK
        text category_name
        text description
        timestamptz created_at
        timestamptz updated_at
    }

    PRODUCTS {
        bigint product_id PK
        integer category_id FK
        text sku
        text product_name
        numeric unit_price
        numeric cost_price
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    ORDERS {
        bigint order_id PK
        bigint customer_id FK
        bigint shipping_address_id FK
        timestamptz order_date
        text status
        numeric total_amount
        timestamptz created_at
        timestamptz updated_at
    }

    ORDER_ITEMS {
        bigint order_item_id PK
        bigint order_id FK
        bigint product_id FK
        integer quantity
        numeric unit_price
        numeric discount_pct
        timestamptz created_at
        timestamptz updated_at
    }

    PAYMENTS {
        bigint payment_id PK
        bigint order_id FK
        text payment_method
        text payment_status
        numeric amount
        text transaction_ref
        timestamptz paid_at
        timestamptz created_at
        timestamptz updated_at
    }
```

### Relationship explanations

| Relationship | Cardinality | Explanation |
|---|---|---|
| Customers → Addresses | One-to-many | A customer can have multiple addresses. |
| Customers → Orders | One-to-many | A customer can place multiple orders. |
| Addresses → Orders | One-to-many | An address can be used as the shipping address for multiple orders. |
| Categories → Products | One-to-many | A category can contain multiple products. |
| Orders → Order Items | One-to-many | An order can contain multiple individual items. |
| Products → Order Items | One-to-many | A product can appear in multiple order items. |
| Orders → Payments | One-to-many | An order can have multiple payment records. |

---

## 3. Analytics Warehouse ERD

The analytics layer is built using dbt models.

It contains two dimension tables and three fact tables:

### Dimension tables

- `dim_customers`: Contains customer information and customer attributes.
- `dim_products`: Contains product information, including the associated category name.

### Fact tables

- `fact_orders`: Contains order-level transactional information.
- `fact_order_items`: Contains individual order-line information, quantities, discounts, and calculated sales amounts.
- `fact_payments`: Contains payment transactions and their mapped status classifications.

### Analytics warehouse relationship diagram

```mermaid
erDiagram
    DIM_CUSTOMERS ||--o{ FACT_ORDERS : places
    FACT_ORDERS ||--o{ FACT_ORDER_ITEMS : contains
    DIM_PRODUCTS ||--o{ FACT_ORDER_ITEMS : describes
    FACT_ORDERS ||--o{ FACT_PAYMENTS : has

    DIM_CUSTOMERS {
        bigint customer_id PK
        text first_name
        text last_name
        text full_name
        text email
        text phone
        date signup_date
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    DIM_PRODUCTS {
        bigint product_id PK
        integer category_id
        text sku
        text product_name
        text category_name
        numeric unit_price
        numeric cost_price
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    FACT_ORDERS {
        bigint order_id PK
        bigint customer_id FK
        bigint shipping_address_id
        timestamptz order_date
        date order_date_key
        text order_status
        numeric order_total_amount
        timestamptz created_at
        timestamptz updated_at
    }

    FACT_ORDER_ITEMS {
        bigint order_item_id PK
        bigint order_id FK
        bigint customer_id
        bigint product_id FK
        integer category_id
        timestamptz order_date
        text order_status
        integer quantity
        numeric unit_price
        numeric discount_pct
        numeric gross_amount
        numeric discount_amount
        numeric net_amount
        boolean is_valid_quantity
        timestamptz created_at
        timestamptz updated_at
    }

    FACT_PAYMENTS {
        bigint payment_id PK
        bigint order_id FK
        text payment_method
        text payment_status
        text status_group
        boolean is_successful
        numeric payment_amount
        text transaction_ref
        timestamptz paid_at
        timestamptz created_at
        timestamptz updated_at
    }
```

### Analytics relationship explanations

| Relationship | Explanation |
|---|---|
| dim_customers → fact_orders | Each order is associated with a customer. |
| fact_orders → fact_order_items | An order can contain multiple order-line records. |
| dim_products → fact_order_items | Each order item describes a particular product. |
| fact_orders → fact_payments | An order can have multiple payment transactions. |

**Modelling note:** `dim_products` contains `category_name`, so a separate category dimension was not created. The `fact_order_items` model also carries customer and category identifiers for analytical convenience.

---

## 4. Data Warehouse Design Decisions

### Staging layer

The staging layer retains the source table structures and original identifiers.

Its main responsibilities are:

- Preserving raw source records.
- Providing a consistent location for extracted data.
- Supporting incremental and full-refresh ingestion.
- Allowing data quality checks before analytical transformations.

### Analytics layer

The analytics layer uses dimensional modelling to make business analysis easier.

Dimension tables provide descriptive information about business entities, while fact tables contain measurable business events.

For example:

- Customer attributes are stored in `dim_customers`.
- Product attributes are stored in `dim_products`.
- Order revenue is available in `fact_orders`.
- Product-level sales amounts are calculated in `fact_order_items`.
- Payment performance is analysed using `fact_payments`.

### Incremental model

`fact_orders` is materialised as an incremental dbt model.

This allows the model to process new and recently updated records without rebuilding the entire table during every execution.

---

## 5. Data Integrity Validation

The source relationships were checked using Python before building the analytical models.

The referential integrity checks returned zero orphaned records for all seven relationships:

- addresses → customers
- products → categories
- orders → customers
- orders → addresses
- order_items → orders
- order_items → products
- payments → orders

The dbt staging and marts tests also validated primary identifiers, uniqueness, relationships, and accepted payment statuses.

---

## 6. Conclusion

The source and staging ERD documents the original retail database structure and its relationships.

The analytics ERD demonstrates how the raw retail data is transformed into a dimensional warehouse that supports reporting and business analysis.

Together, these diagrams provide a clear representation of the data architecture, from source extraction through transformation to analytical reporting.

**Project:** Online Retail Data Platform  
**Source database:** Supabase PostgreSQL  
**Warehouse:** Local PostgreSQL  
**Ingestion:** Python  
**Transformation:** dbt