-- Query index proposal for orders
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_02_orders_customer_status ON orders (customer_id, status);
