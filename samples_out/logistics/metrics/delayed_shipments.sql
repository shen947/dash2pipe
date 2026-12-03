-- Delayed Shipments
-- Count of shipments flagged as delayed.
-- source: seen | confidence: medium
SELECT COUNT(*) FROM shipments WHERE delayed
