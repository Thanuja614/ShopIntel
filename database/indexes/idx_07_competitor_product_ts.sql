-- Query index proposal for competitor_listings
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_07_competitor_product_ts ON competitor_listings (product_id, captured_at DESC);
