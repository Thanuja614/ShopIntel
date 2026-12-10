-- Query index proposal for order_items
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_03_order_items_product ON order_items (product_id, order_id);
