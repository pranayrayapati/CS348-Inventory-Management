PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS categories (
    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS products (
    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category_id INTEGER NOT NULL,
    price REAL NOT NULL CHECK (price >= 0),
    quantity INTEGER NOT NULL CHECK (quantity >= 0),
    description TEXT NOT NULL DEFAULT '',

    FOREIGN KEY (category_id)
        REFERENCES categories(category_id)
);

-- Index 1: Category filtering
CREATE INDEX IF NOT EXISTS idx_products_category
ON products(category_id);

-- Index 2: Price range filtering
CREATE INDEX IF NOT EXISTS idx_products_price
ON products(price);

-- Index 3: Quantity range filtering
CREATE INDEX IF NOT EXISTS idx_products_quantity
ON products(quantity);

-- Index 4: Report sorting
CREATE INDEX IF NOT EXISTS idx_products_name
ON products(name);