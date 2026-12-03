-- Enterprise MRR
-- MRR from the Enterprise plan only (the fourth bar of the chart).
-- source: seen | confidence: medium
SELECT SUM(s.mrr) FROM subscriptions s JOIN plans p ON s.plan_id = p.plan_id WHERE p.name = 'Enterprise'
