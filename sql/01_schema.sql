-- Schema for the e-commerce analytics database (SQLite)

DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id         TEXT PRIMARY KEY,
    signup_date         DATE NOT NULL,
    city                TEXT,                 -- can be missing in the source data
    city_tier           TEXT NOT NULL,        -- Tier 1 / Tier 2 / Tier 3
    acquisition_channel TEXT NOT NULL,
    gender              TEXT,
    age_band            TEXT                  -- can be missing in the source data
);

CREATE TABLE products (
    product_id   TEXT PRIMARY KEY,
    product_name TEXT NOT NULL,
    category     TEXT NOT NULL,
    sub_category TEXT NOT NULL,
    brand        TEXT NOT NULL,
    mrp          INTEGER NOT NULL,            -- list price, INR
    launch_date  DATE NOT NULL
);

CREATE TABLE orders (
    order_id        TEXT PRIMARY KEY,
    customer_id     TEXT NOT NULL REFERENCES customers (customer_id),
    order_ts        DATETIME NOT NULL,
    order_date      DATE NOT NULL,
    order_month     TEXT NOT NULL,            -- 'YYYY-MM', handy for grouping
    payment_method  TEXT NOT NULL,
    order_status    TEXT NOT NULL,            -- Delivered / Returned / RTO / Cancelled
    coupon_discount INTEGER NOT NULL DEFAULT 0,
    shipping_fee    INTEGER NOT NULL DEFAULT 0,
    device          TEXT
);

CREATE TABLE order_items (
    order_id      TEXT NOT NULL REFERENCES orders (order_id),
    line_no       INTEGER NOT NULL,
    product_id    TEXT NOT NULL REFERENCES products (product_id),
    quantity      INTEGER NOT NULL,
    mrp           INTEGER NOT NULL,
    selling_price INTEGER NOT NULL,           -- price per unit after product discount
    PRIMARY KEY (order_id, line_no)
);

CREATE INDEX idx_orders_customer ON orders (customer_id);
CREATE INDEX idx_orders_month    ON orders (order_month);
CREATE INDEX idx_items_product   ON order_items (product_id);
