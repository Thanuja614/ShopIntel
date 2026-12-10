-- Query index proposal for customer_interactions
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_08_interactions_customer_ts ON customer_interactions (customer_id, created_at DESC);
