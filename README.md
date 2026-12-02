# Hello Guys.

### 1. The source database

The source is a PostgreSQL database hosted on Supabase, in the `shop` schema. This is the **source ERD**, which describes the transactional (OLTP) system you will read from. Your own **warehouse ERD** (the star schema) is something you design in Part B.

```mermaid
erDiagram
    CUSTOMERS ||--o{ ADDRESSES : "has"
    CUSTOMERS ||--o{ ORDERS : "places"
    ADDRESSES ||--o{ ORDERS : "ships to"
    CATEGORIES ||--o{ PRODUCTS : "classifies"
    ORDERS ||--|{ ORDER_ITEMS : "contains"
    PRODUCTS ||--o{ ORDER_ITEMS : "sold as"
    ORDERS ||--o{ PAYMENTS : "paid by"

    CATEGORIES {
        int category_id PK
        text category_name UK
        text description
        timestamptz created_at
        timestamptz updated_at
    }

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

    PRODUCTS {
        bigint product_id PK
        int category_id FK
        text sku UK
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
        int quantity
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

| Table | What it holds |
|---|---|
| `categories` | Product categories |
| `customers` | Registered customers |
| `addresses` | Billing and shipping addresses |
| `products` | Product catalogue with price and cost |
| `orders` | Order headers (status, total, date) |
| `order_items` | Line items per order (**the largest table**) |
| `payments` | Payment attempts per order |

**Important facts about this data:**

- Every table has `created_at` and `updated_at`.
- The data **changes over time**. New orders arrive and existing orders change status.
- The data is **not clean**.
