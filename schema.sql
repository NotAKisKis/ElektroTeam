
CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
        CHECK (length(trim(name)) BETWEEN 1 AND 100),
    description TEXT
        CHECK (length(trim(description)) BETWEEN 1 AND 400)
) STRICT;

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL
        CHECK (length(trim(name)) BETWEEN 1 AND 150),
    description TEXT
        CHECK (length(trim(description)) BETWEEN 1 AND 1000),
    price_grosz INTEGER NOT NULL
        CHECK (price_grosz >= 0),
    stock INTEGER NOT NULL
        CHECK (stock >= 0),
    category_id INTEGER NOT NULL,

    discount_type TEXT NOT NULL DEFAULT 'none'
        CHECK (discount_type IN ('none', 'percent', 'fixed')),
    discount_value INTEGER NOT NULL DEFAULT 0
        CHECK (discount_value >= 0),

    image_url TEXT
        CHECK (length(trim(image_url)) BETWEEN 1 AND 2048),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    archived INTEGER NOT NULL DEFAULT 0 CHECK (archived IN (0, 1)),

    FOREIGN KEY (category_id)
        REFERENCES categories(id)
        ON DELETE RESTRICT,

    CHECK (
        (discount_type = 'none' AND discount_value = 0)
        OR
        (discount_type = 'percent'
            AND discount_value BETWEEN 0 AND 100)
        OR
        (discount_type = 'fixed'
            AND discount_value <= price_grosz)
    )
) STRICT;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    is_staff INTEGER NOT NULL DEFAULT 0 CHECK (is_staff IN (0, 1))
) STRICT;

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    csrf_token TEXT NOT NULL,
    expires_at INTEGER NOT NULL
) STRICT;

CREATE INDEX IF NOT EXISTS sessions_expiry ON sessions(expires_at);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY,
    request_id TEXT NOT NULL UNIQUE,
    request_hash TEXT NOT NULL,
    contact_name TEXT NOT NULL,
    contact_email TEXT NOT NULL,
    address TEXT NOT NULL,
    total_grosz INTEGER NOT NULL CHECK (total_grosz >= 0),
    status TEXT NOT NULL DEFAULT 'new'
        CHECK (status IN ('new', 'processing', 'shipped', 'completed', 'cancelled')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TEXT
) STRICT;

CREATE TABLE IF NOT EXISTS order_items (
    order_id INTEGER NOT NULL REFERENCES orders(id) ON DELETE RESTRICT,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    product_name TEXT NOT NULL,
    unit_price_grosz INTEGER NOT NULL CHECK (unit_price_grosz >= 0),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (order_id, product_id)
) STRICT;

CREATE INDEX IF NOT EXISTS orders_status ON orders(status);

CREATE TABLE IF NOT EXISTS order_events (
    order_id INTEGER PRIMARY KEY REFERENCES orders(id) ON DELETE RESTRICT,
    completed_at TEXT NOT NULL,
    total_grosz INTEGER NOT NULL CHECK (total_grosz >= 0),
    published_at TEXT
) STRICT;
