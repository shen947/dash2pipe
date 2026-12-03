-- MRR
-- Monthly recurring revenue: sum of the monthly amount over active subscriptions.
-- source: seen | confidence: high
SELECT SUM(mrr) FROM subscriptions
