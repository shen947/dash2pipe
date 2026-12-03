-- On-time Rate
-- Share of shipments that were not delayed, as a percentage.
-- source: seen | confidence: medium
SELECT 100.0 * AVG(CASE WHEN delayed THEN 0 ELSE 1 END) FROM shipments
