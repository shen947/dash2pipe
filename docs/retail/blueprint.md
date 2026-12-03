# Demo Retail Co. - Sales overview

> Inference, not the real schema. dash2pipe read one screenshot and guessed how the data behind it could be modelled. Nothing here is known about any real system.

## Metrics

| Metric | Definition | Aggregation | On screen | Source | Confidence |
|---|---|---|---|---|---|
| Total Sales | Sum of order amounts over the year, all regions. | sum | AED 1.2M | seen | high |
| Orders | Number of orders, one row per order. | count | 1,500 | seen | high |
| Avg Order Value | Average order amount (Total Sales divided by Orders). | avg | AED 800 | seen | high |
| Return Rate | Share of orders that were returned, as a percentage. | ratio | 4.2% | seen | medium |
| UAE Sales | Sum of order amounts for the UAE region only. | sum | AED 640K | seen | medium |

## Data model

```mermaid
erDiagram
    sales {
        int order_id PK
        int region_id FK
        date order_date
        float amount
        bool returned
    }
    regions {
        int region_id PK
        text name
    }
    sales }o--|| regions : "region_id"
```

## Tables

- **sales** (fact): `order_id` (int, key), `region_id` (int, key), `order_date` (date, dimension), `amount` (float, measure), `returned` (bool, dimension)
- **regions** (dim): `region_id` (int, key), `name` (text, dimension)
