-- Active Customers
-- Number of active customers, one subscription row each.
-- source: seen | confidence: high
SELECT COUNT(DISTINCT plan_id) FROM subscriptions
