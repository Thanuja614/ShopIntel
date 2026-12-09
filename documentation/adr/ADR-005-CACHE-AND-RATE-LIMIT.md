# ADR-005: Analytics Cache & Rate Limiting

Caches heavy multi-table BI aggregations per `business_id` and enforces sliding-window endpoint rate limits.
