-- Monthly Churn
-- Share of subscriptions that churned, as a percentage.
-- source: seen | confidence: medium
SELECT 100.0 * AVG(CASE WHEN churned THEN 1 ELSE 0 END) FROM subscriptions
