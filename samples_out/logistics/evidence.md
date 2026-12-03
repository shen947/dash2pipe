Inference, not the real schema.

dash2pipe read one screenshot and guessed how the data behind it could be modelled. Nothing here is known about any real system.

## Read from the screenshot
- **Shipments**: Number of shipments, one row per shipment. (shown as `12,400`; confidence high)
- **Freight Cost**: Total freight cost across all shipments. (shown as `USD 3.1M`; confidence high)
- **Cost per Shipment**: Average freight cost per shipment (Freight Cost divided by Shipments). (shown as `USD 250`; confidence high)
- **On-time Rate**: Share of shipments that were not delayed, as a percentage. (shown as `93%`; confidence medium)
- **Delayed Shipments**: Count of shipments flagged as delayed. (shown as `870`; confidence medium)

## Guessed
- (none)

## Round-trip check

The synthetic data was built so the numbers on screen should be reproducible. Each metric's SQL was run on it and compared (1% tolerance).

match 3 · mismatch 0 · unchecked 2 · sql_invalid 0

| Metric | Status | On screen | Reproduced | Detail |
|---|---|---|---|---|
| Shipments | match | 12,400.00 | 12,400.00 | off by 0.0% |
| Freight Cost | match | 3,100,000.00 | 3,100,000.00 | off by 0.0% |
| Cost per Shipment | match | 250.00 | 250.00 | off by 0.0% |
| On-time Rate | unchecked | 93.00 |  | v1 can only reproduce sum, count and avg metrics (this one is ratio) |
| Delayed Shipments | unchecked | 870.00 |  | filtered metric: v1 does not seed data for filters |

## Notes
- Bundled demo: the blueprint was written by hand to match the bundled sample screenshot, so the demo needs no API key.
- On-time Rate and Delayed Shipments agree with each other (870 of 12,400 is 7%, so 93% on time), but v1 reports them as unchecked because they are a ratio and a filtered count.
- The bar chart (shipments by mode) and line chart (shipments per month) were not turned into metrics.
