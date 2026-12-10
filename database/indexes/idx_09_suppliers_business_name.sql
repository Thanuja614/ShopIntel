-- Query index proposal for suppliers
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_09_suppliers_business_name ON suppliers (business_id, name);
