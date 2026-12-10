-- Query index proposal for marketing_campaigns
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_06_campaigns_status_dates ON marketing_campaigns (business_id, status, start_date);
