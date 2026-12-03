Inference, not the real schema.

dash2pipe read one screenshot and guessed how the data behind it could be modelled. Nothing here is known about any real system.

## Read from the screenshot
- **MRR**: Monthly recurring revenue: sum of the monthly amount over active subscriptions. (shown as `AED 480K`; confidence high)
- **Active Customers**: Number of active customers, one subscription row each. (shown as `320`; confidence high)
- **ARPA**: Average revenue per account: average monthly amount per subscription. (shown as `AED 1,500`; confidence high)
- **Monthly Churn**: Share of subscriptions that churned, as a percentage. (shown as `2.1%`; confidence medium)
- **Enterprise MRR**: MRR from the Enterprise plan only (the fourth bar of the chart). (shown as `120K`; confidence medium)

## Guessed
- (none)

## Round-trip check

The synthetic data was built so the numbers on screen should be reproducible. Each metric's SQL was run on it and compared (1% tolerance).

match 2 · mismatch 1 · unchecked 2 · sql_invalid 0

| Metric | Status | On screen | Reproduced | Detail |
|---|---|---|---|---|
| MRR | match | 480,000.00 | 480,000.00 | off by 0.0% |
| Active Customers | mismatch | 320.00 | 20.00 | off by 93.8% |
| ARPA | match | 1,500.00 | 1,500.00 | off by 0.0% |
| Monthly Churn | unchecked | 2.10 |  | v1 can only reproduce sum, count and avg metrics (this one is ratio) |
| Enterprise MRR | unchecked | 120,000.00 |  | filtered metric: v1 does not seed data for filters |

## Notes
- Bundled demo with a deliberate mistake: the Active Customers query counts distinct plans instead of rows. It is a plausible slip, and the round-trip check catches it as a mismatch.
- Trial to Paid (18%) was not modelled: it needs a trials table that the screenshot gives no evidence for.
- Monthly Churn and Enterprise MRR are shown as unchecked: v1 only reproduces unfiltered sum, count and avg metrics.
