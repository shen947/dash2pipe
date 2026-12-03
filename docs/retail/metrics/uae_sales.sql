-- UAE Sales
-- Sum of order amounts for the UAE region only.
-- source: seen | confidence: medium
SELECT SUM(s.amount) FROM sales s JOIN regions r ON s.region_id = r.region_id WHERE r.name = 'UAE'
