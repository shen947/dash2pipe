-- Return Rate
-- Share of orders that were returned, as a percentage.
-- source: seen | confidence: medium
SELECT 100.0 * AVG(CASE WHEN returned THEN 1 ELSE 0 END) FROM sales
