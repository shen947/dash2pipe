# Skyline Cloud - Subscription health

> Inference, not the real schema. dash2pipe read one screenshot and guessed how the data behind it could be modelled. Nothing here is known about any real system.

## Metrics

| Metric | Definition | Aggregation | On screen | Source | Confidence |
|---|---|---|---|---|---|
| MRR | Monthly recurring revenue: sum of the monthly amount over active subscriptions. | sum | AED 480K | seen | high |
| Active Customers | Number of active customers, one subscription row each. | count | 320 | seen | high |
| ARPA | Average revenue per account: average monthly amount per subscription. | avg | AED 1,500 | seen | high |
| Monthly Churn | Share of subscriptions that churned, as a percentage. | ratio | 2.1% | seen | medium |
| Enterprise MRR | MRR from the Enterprise plan only (the fourth bar of the chart). | sum | 120K | seen | medium |

## Data model

```mermaid
erDiagram
    subscriptions {
        int subscription_id PK
        int customer_id FK
        int plan_id FK
        date started_on
        float mrr
        bool churned
    }
    customers {
        int customer_id PK
        text company
        text country
    }
    plans {
        int plan_id PK
        text name
    }
    subscriptions }o--|| customers : "customer_id"
    subscriptions }o--|| plans : "plan_id"
```

## Tables

- **subscriptions** (fact): `subscription_id` (int, key), `customer_id` (int, key), `plan_id` (int, key), `started_on` (date, dimension), `mrr` (float, measure), `churned` (bool, dimension)
- **customers** (dim): `customer_id` (int, key), `company` (text, dimension), `country` (text, dimension)
- **plans** (dim): `plan_id` (int, key), `name` (text, dimension)
