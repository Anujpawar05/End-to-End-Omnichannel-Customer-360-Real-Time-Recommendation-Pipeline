# Customer360 — Phase 01 Source Data Dictionary

Date: 2026-12-04 | Revision: 0.1 | Discovery-level logical contract; physical design pending Phase 02.

## Source register

| Source | Format | Grain | V1 target | Evidence/status |
|---|---|---|---:|---|
| REES46 October 2019 | CSV | One recorded event per source row | 10,000,000 | Local file verified and profiled: 42,448,764 rows; 5,668,612,855 bytes |
| CRM | PostgreSQL | One customer profile in baseline extract | 100,000 | Approved synthetic strategy; not generated |
| Offline POS | CSV | One transaction line | 500,000 | Approved synthetic strategy; not generated |
| Mobile | JSON | One application event | 1,000,000 | Approved synthetic strategy; not generated |

Real source: `D:\Projects\Customer_360\rees46\2019-Oct.csv`. Provider: https://rees46.com/en/datasets ; distribution: https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store. Local inspection completed; cloud processing and redistribution permission unresolved. Do not upload the raw file to cloud or GitHub until appropriate permission is established. Synthetic sources are planned, not validated runtime data.

## REES46 web events (observed header; logical types)

| Attribute | Logical type | Nullable in discovery contract | Meaning and checks |
|---|---|---|---|
| event_time | Timezone-aware timestamp | No | Activity time; parseable, timezone present, October 2019 in parsed offset; exact UTC offset not verified |
| event_type | Text | No | Observed values view/cart/purchase |
| product_id | Integer | No | Product identifier; digit-only checked, numeric bounds pending |
| category_id | Large integer | No | Category identifier; digit-only checked, numeric bounds pending |
| category_code | Text | Yes | Product category classification |
| brand | Text | Yes | Product brand |
| price | Decimal | No | Event-associated product price; finite and nonnegative; scale/currency/order semantics pending |
| user_id | Integer | No | Source-scoped customer identifier; digit-only checked, numeric bounds pending |
| user_session | UUID-shaped text | Yes | Session identifier; nonblank shape checked, ownership pending |

Verified user terminal evidence: 42,448,764 records; 0 malformed row widths; view 40,779,399, cart 926,516, purchase 742,849; missing category_code 13,515,609, brand 6,113,008, user_session 2 (both cart); no other blank values. Invalid timestamp/date-month/ID-digit/finite-price checks and negative price counts all zero. Zero prices 68,673 (view 68,523, cart 150, purchase 0). Invalid nonblank session formats 0. Consecutive identical row repeats 6,497 (not exhaustive duplicates). Full structural scan 119.34 seconds, not an ELT benchmark. Retain original events, distinguish source repeats from replay duplicates, flag missing sessions and zero prices; final handling in Phase 02. Purchase event price is not proven order revenue. No unique source event ID observed.

## Synthetic CRM (approved conceptual fields; proposed logical contracts)

| Attribute | Logical type | Nullable (proposal) | Meaning |
|---|---|---|---|
| crm_customer_id | Text | No | Source profile key |
| web_user_id | Integer | Yes | Controlled association to selected web ID |
| customer_name | Text | No | Fictional label |
| email | Text | Yes | Artificial address under example.invalid |
| city | Text | Yes | Simulated location |
| loyalty_id | Text | Yes | Controlled matching evidence |
| loyalty_tier | Text | Yes | Simulated classification |
| created_at | Timestamp | No | Profile creation time |
| updated_at | Timestamp | No | Source modification time; at or after creation |

Target 70,000 linked and 30,000 synthetic-only profiles; feasibility of distinct selected web cohort pending. Separate history and fault fixtures from baseline counts.

## Synthetic POS (approved conceptual fields; proposed logical contracts)

| Attribute | Logical type | Nullable (proposal) | Meaning |
|---|---|---|---|
| transaction_id | Text | No | Purchase identifier |
| line_id | Text | No | Line identifier within transaction |
| pos_customer_id | Text | No | Source-scoped customer ID |
| loyalty_id | Text | Yes | Controlled cross-channel evidence |
| store_id | Text | No | Simulated store |
| product_id | Integer | No | Product reference |
| quantity | Integer | No | Positive units in valid baseline |
| unit_price | Decimal | No | Nonnegative simulated price |
| transaction_time | Timestamp | No | Simulated purchase time |

Proposed line grain key (transaction_id, line_id); financial reconciliation based on quantity times unit price within documented currency assumptions. No actual revenue claim.

## Synthetic mobile (approved conceptual fields; proposed logical contracts)

| Attribute | Logical type | Nullable (proposal) | Meaning |
|---|---|---|---|
| event_id | Text | No | Source event identifier |
| app_user_id | Text | No | Source-scoped app identity |
| email | Text | Yes | Artificial identity evidence |
| session_id | Text | No | Simulated session ID |
| event_type | Text | No | View/cart/purchase |
| product_id | Integer | No | Product reference |
| price | Decimal | No | Simulated event-associated price |
| device_type | Text | No | Android or iOS |
| event_time | Timestamp | No | Simulated event time |

## Shared rules and unresolved gates

- All synthetic nullability, key choices, formats and validation rules above are discovery proposals, not implemented constraints; final contracts and physical types in Phase 02.
- Source namespaces and synthetic provenance required; use controlled associations, not real identity inference. Keep truth labels separate and held-out scoring entity-disjoint. Fault fixtures separately identified.
- Preserve original data and source occurrence lineage. Define replay keys, timestamp handling, numeric bounds, session ownership, duplicate semantics, price/currency and transaction rules in Phase 02.
- Validate at least 70,000 distinct eligible web IDs within the eventual V1 cohort before generating linked profiles; no cohort selection frozen here.
- Cloud use/redistribution rights unresolved; keep raw file local and exclude rees46/ from Git. Obtain sufficient usage permission before cloud ingestion; do not treat public availability as blanket authorization.
- No synthetic generation, infrastructure provisioning, or pipeline implementation performed.
