CREATE TABLE IF NOT EXISTS search_products (
    product_id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    normalized_name TEXT,
    product_type TEXT DEFAULT 'book',
    price INT,
    rating FLOAT,
    review_count INT,
    stock INT,
    category TEXT,
    brand TEXT,
    content TEXT,
    attributes JSONB DEFAULT '{}', -- Flexible metadata for different categories
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_search_products_normalized_name ON search_products (normalized_name);
CREATE INDEX IF NOT EXISTS idx_search_products_price ON search_products (price);
CREATE INDEX IF NOT EXISTS idx_search_products_rating ON search_products (rating);
CREATE INDEX IF NOT EXISTS idx_search_products_review_count ON search_products (review_count);
CREATE INDEX IF NOT EXISTS idx_search_products_stock ON search_products (stock);
CREATE INDEX IF NOT EXISTS idx_search_products_category ON search_products (category);
CREATE INDEX IF NOT EXISTS idx_search_products_product_type ON search_products (product_type);
CREATE INDEX IF NOT EXISTS idx_search_products_brand ON search_products (brand);
CREATE INDEX IF NOT EXISTS idx_search_products_attributes ON search_products USING GIN (attributes);
