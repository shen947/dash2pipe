-- Freight Cost
-- Total freight cost across all shipments.
-- source: seen | confidence: high
SELECT SUM(freight_cost) FROM shipments
