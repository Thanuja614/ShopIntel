-- Query index proposal for orders
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_01_orders_business_created ON orders (business_id, created_at DESC);
