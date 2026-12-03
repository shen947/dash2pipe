Inference, not the real schema.

dash2pipe read one screenshot and guessed how the data behind it could be modelled. Nothing here is known about any real system.

## Read from the screenshot
- **Total Sales**: Sum of order amounts over the year, all regions. (shown as `AED 1.2M`; confidence high)
- **Orders**: Number of orders, one row per order. (shown as `1,500`; confidence high)
- **Avg Order Value**: Average order amount (Total Sales divided by Orders). (shown as `AED 800`; confidence high)
- **Return Rate**: Share of orders that were returned, as a percentage. (shown as `4.2%`; confidence medium)
- **UAE Sales**: Sum of order amounts for the UAE region only. (shown as `AED 640K`; confidence medium)

## Guessed
- (none)

## Round-trip check

The synthetic data was built so the numbers on screen should be reproducible. Each metric's SQL was run on it and compared (1% tolerance).

match 3 · mismatch 0 · unchecked 2 · sql_invalid 0

| Metric | Status | On screen | Reproduced | Detail |
|---|---|---|---|---|
| Total Sales | match | 1,200,000.00 | 1,200,000.00 | off by 0.0% |
| Orders | match | 1,500.00 | 1,500.00 | off by 0.0% |
| Avg Order Value | match | 800.00 | 800.00 | off by 0.0% |
| Return Rate | unchecked | 4.20 |  | v1 can only reproduce sum, count and avg metrics (this one is ratio) |
| UAE Sales | unchecked | 640,000.00 |  | filtered metric: v1 does not seed data for filters |

## Notes
- Bundled demo: this blueprint was written by hand to match the bundled sample screenshot, so the demo needs no API key.
- Return Rate and UAE Sales are shown as unchecked: v1 only reproduces unfiltered sum, count and avg metrics.
- The bar chart (sales by region) and line chart (orders per month) were not turned into metrics.
