# Gulfline Freight - Operations

> Inference, not the real schema. dash2pipe read one screenshot and guessed how the data behind it could be modelled. Nothing here is known about any real system.

## Metrics

| Metric | Definition | Aggregation | On screen | Source | Confidence |
|---|---|---|---|---|---|
| Shipments | Number of shipments, one row per shipment. | count | 12,400 | seen | high |
| Freight Cost | Total freight cost across all shipments. | sum | USD 3.1M | seen | high |
| Cost per Shipment | Average freight cost per shipment (Freight Cost divided by Shipments). | avg | USD 250 | seen | high |
| On-time Rate | Share of shipments that were not delayed, as a percentage. | ratio | 93% | seen | medium |
| Delayed Shipments | Count of shipments flagged as delayed. | count | 870 | seen | medium |

## Data model

```mermaid
erDiagram
    shipments {
        int shipment_id PK
        int lane_id FK
        int mode_id FK
        date shipped_on
        float freight_cost
        bool delayed
    }
    lanes {
        int lane_id PK
        text origin
        text destination
    }
    modes {
        int mode_id PK
        text name
    }
    shipments }o--|| lanes : "lane_id"
    shipments }o--|| modes : "mode_id"
```

## Tables

- **shipments** (fact): `shipment_id` (int, key), `lane_id` (int, key), `mode_id` (int, key), `shipped_on` (date, dimension), `freight_cost` (float, measure), `delayed` (bool, dimension)
- **lanes** (dim): `lane_id` (int, key), `origin` (text, dimension), `destination` (text, dimension)
- **modes** (dim): `mode_id` (int, key), `name` (text, dimension)
