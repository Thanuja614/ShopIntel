-- Query index proposal for products
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_05_products_business_sku ON products (business_id, sku);
