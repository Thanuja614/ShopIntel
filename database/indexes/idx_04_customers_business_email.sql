-- Query index proposal for customers
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_04_customers_business_email ON customers (business_id, email);
